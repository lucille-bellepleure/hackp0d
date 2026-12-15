// To compile on the pi (after installing pigpio):
// gcc -Wall -pthread -o click click.c -lpigpio -lrt

#include <pigpio.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h> 
#include <string.h> 
#include <sys/types.h> 
#include <sys/socket.h> 
#include <arpa/inet.h> 
#include <netinet/in.h> 

#define CLOCK_PIN 23
#define DATA_PIN 5   // GPIO25 is the LCD reset line
#define HAPTIC_PIN 26
#define BACKLIGHT_PIN 18  // LCD BL, hardware PWM0
#define BRIGHTNESS_PORT 9091  // UDP in: 1 byte, 0-100 %
#define BACKLIGHT_PWM_HZ 2000
// Soft power (docs/power-switch.md): the Hold switch "on" leg is sensed through a
// Schottky diode on HOLD_SENSE_PIN (pulled up, reads 0 when the switch is off).
// The latch pin (GPIO17) is driven by the gpio-poweroff overlay, not by this program.
#define HOLD_SENSE_PIN 27
#define HOLD_OFF_MS 1000      // switch must read "off" this long before we shut down
#define BIT_COUNT 32
#define PORT 9090 
#define MAXLINE 1024 

#define CENTER_BUTTON_BIT 7
#define LEFT_BUTTON_BIT 9
#define RIGHT_BUTTON_BIT 8
#define UP_BUTTON_BIT 11
#define DOWN_BUTTON_BIT 10
#define WHEEL_TOUCH_BIT 29

#define BUFFER_SIZE 3
#define BUTTON_INDEX 0
#define BUTTON_STATE_INDEX 1
#define WHEEL_POSITION_INDEX 2

// used to store the current packet
uint32_t bits = 0;
// used to store the previous full packet
uint32_t lastBits = 0;
uint8_t bitIndex = 0;
uint8_t oneCount = 0;
uint8_t recording = 0;
// indicates whether the data pin is high or low
uint8_t dataBit = 1;
uint8_t lastPosition = 255;
volatile int hapticOn = 0;

void onStopSignal(int sig) {
    gpioTerminate();
    exit(0);
}

// Called every 10 ms by pigpio: end a haptic pulse that was started by hapticPulse().
int holdOffMs = 0;
int shutdownStarted = 0;

// Called every 10 ms: debounce the Hold switch; when it stays off, power down cleanly.
// The power itself is cut at the very end of shutdown by gpio-poweroff (GPIO17 -> low).
void checkHoldSwitch(void) {
    if (shutdownStarted) return;
    if (gpioRead(HOLD_SENSE_PIN) == 0) {
        holdOffMs += 10;
        if (holdOffMs >= HOLD_OFF_MS) {
            shutdownStarted = 1;
            printf("hold switch off: shutting down\n");
            fflush(stdout);
            if (fork() == 0) {
                execl("/usr/bin/systemctl", "systemctl", "poweroff", "--no-block", (char *)NULL);
                _exit(1);
            }
        }
    } else {
        holdOffMs = 0;
    }
}

void hapticOff(void) {
    if (hapticOn && --hapticOn == 0) {
        gpioWrite(HAPTIC_PIN, 0);
    }
    checkHoldSwitch();
}

void hapticPulse(void) {
    gpioWrite(HAPTIC_PIN, 1);
    hapticOn = 1;   // off at the next timer tick (<= 10 ms)
}

char buttons[] = { 
    CENTER_BUTTON_BIT, 
    LEFT_BUTTON_BIT, 
    RIGHT_BUTTON_BIT, 
    UP_BUTTON_BIT, 
    DOWN_BUTTON_BIT, 
    WHEEL_TOUCH_BIT
};

// all valid click wheel packets start with this
const uint32_t PACKET_START = 0b01101;

int sockfd; 
char buffer[BUFFER_SIZE]; 
char prev_buffer[BUFFER_SIZE];
struct sockaddr_in servaddr; 

// helper function to print packets as binary
void printBinary(uint32_t value) {
    for(uint8_t i = 0; i < 32; i++) {
        if (value & 1)
            printf("1");
        else
            printf("0");

        value >>= 1;
    }
    printf("\n");
}

// parse packet and broadcast data
void sendPacket() {
    if ((bits & PACKET_START) != PACKET_START) {
        return;
    }
    for (size_t i = 0; i < BUFFER_SIZE; i++) {
        buffer[i] = -1;
    }
    
    for (size_t i = 0; i < sizeof(buttons); i++) {
        char buttonIndex = buttons[i];
        if ((bits >> buttonIndex) & 1 && !((lastBits >> buttonIndex) & 1)) {
            buffer[BUTTON_INDEX] = buttonIndex;
            buffer[BUTTON_STATE_INDEX] = 1;
            printf("button pressed: %d\n", buttonIndex);
        } else if (!((bits >> buttonIndex) & 1) && (lastBits >> buttonIndex) & 1) {
            buffer[BUTTON_INDEX] = buttonIndex;
            buffer[BUTTON_STATE_INDEX] = 0;
            printf("button released: %d\n", buttonIndex);
        }
    }
    uint8_t wheelPosition = (bits >> 16) & 0xFF;
    // send haptics every other position. too sensitive otherwise
    if (wheelPosition != lastPosition && wheelPosition % 2 == 0) {
        hapticPulse();
        lastPosition = wheelPosition;
    }
    buffer[WHEEL_POSITION_INDEX] = wheelPosition;
    if (memcmp(prev_buffer, buffer, BUFFER_SIZE) == 0) {
        return;
    }
    printf("position %d\n", wheelPosition);
    lastBits = bits;
    sendto(sockfd, (const char *)buffer, BUFFER_SIZE, 
        MSG_CONFIRM, (const struct sockaddr *) &servaddr,  
            sizeof(servaddr)); 
    memcpy(prev_buffer, buffer, BUFFER_SIZE);
}

// Function to set the kth bit of n 
int setBit(int n, int k) { 
    return (n | (1 << (k - 1))); 
} 
  
// Function to clear the kth bit of n 
int clearBit(int n, int k) { 
    return (n & (~(1 << (k - 1)))); 
} 

void onClockEdge(int gpio, int level, uint32_t tick) {
    if (!level) {
        // only care about rising edge
        return;
    }
    if (dataBit == 0) {
        recording = 1;
        oneCount = 0;
    } else {
        // 32 1's in a row means we're definitely not in the middle of a packet
        if (++oneCount >= BIT_COUNT) {
            recording = 0;
            bitIndex = 0;
        }
    }
    // in the middle of the packet
    if (recording == 1) {
        if (dataBit) {
            bits = setBit(bits, bitIndex);
        } else {
            bits = clearBit(bits, bitIndex);
        }
        // we've collected the whole packet
        if (++bitIndex == 32) {
            bitIndex = 0;
            sendPacket();
        }
    }
}

void onDataEdge(int gpio, int level, uint32_t tick) {
    dataBit = level;
}

int main(void *args){
  
    // Creating socket file descriptor 
    if ( (sockfd = socket(AF_INET, SOCK_DGRAM, 0)) < 0 ) { 
        perror("socket creation failed"); 
        exit(EXIT_FAILURE); 
    } 
  
    memset(&servaddr, 0, sizeof(servaddr)); 
      
    servaddr.sin_family = AF_INET; 
    servaddr.sin_port = htons(PORT); 
    servaddr.sin_addr.s_addr = INADDR_ANY; 

    if (gpioInitialise() < 0) {
       exit(1);
    }
    // pigpio installs its own signal handlers; make SIGTERM/SIGINT stop us cleanly
    // (the main thread blocks in recv() below, so systemd would otherwise hang).
    gpioSetSignalFunc(SIGTERM, onStopSignal);
    gpioSetSignalFunc(SIGINT, onStopSignal);

    // Haptic pulse: plain GPIO high, switched off again by a 10 ms timer. (A DMA wave
    // used to do this, but waves disturb the hardware PWM that dims the backlight.)
    gpioSetMode(HAPTIC_PIN, PI_OUTPUT);
    gpioWrite(HAPTIC_PIN, 0);
    gpioSetTimerFunc(0, 10, hapticOff);

    // Hold switch sense: unconnected it reads 1 (pull-up), so nothing happens.
    gpioSetMode(HOLD_SENSE_PIN, PI_INPUT);
    gpioSetPullUpDown(HOLD_SENSE_PIN, PI_PUD_UP);
    gpioSetPullUpDown(CLOCK_PIN, PI_PUD_UP);
    gpioSetPullUpDown(DATA_PIN, PI_PUD_UP);
    gpioSetAlertFunc(CLOCK_PIN, onClockEdge);
    gpioSetAlertFunc(DATA_PIN, onDataEdge);

    // Edges are handled by pigpio callbacks. The main thread just waits for
    // backlight brightness requests from the UI (0 = off, 100 = full).
    int blfd = socket(AF_INET, SOCK_DGRAM, 0);
    struct sockaddr_in bladdr;
    memset(&bladdr, 0, sizeof(bladdr));
    bladdr.sin_family = AF_INET;
    bladdr.sin_addr.s_addr = htonl(INADDR_LOOPBACK);
    bladdr.sin_port = htons(BRIGHTNESS_PORT);
    if (blfd < 0 || bind(blfd, (const struct sockaddr *)&bladdr, sizeof(bladdr)) < 0) {
        perror("brightness socket");
        while(1) sleep(60);
    }
    while(1) {
        unsigned char level;
        if (recv(blfd, &level, 1, 0) != 1) continue;
        if (level > 100) level = 100;
        gpioHardwarePWM(BACKLIGHT_PIN, BACKLIGHT_PWM_HZ, level * 10000);
    }
    gpioTerminate();
}