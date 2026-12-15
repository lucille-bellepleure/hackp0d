/*
 * HACKP0D 3D SCAFFOLD
 * Internal frame/scaffold for iPod 4th gen mod
 * 
 * Components:
 * - Raspberry Pi Zero 2 W
 * - 2" Waveshare 320x240 display  
 * - LiPo battery
 * - Seeed LiPo Rider Plus (charger + 5V boost)
 * - Clickwheel connector space
 */

// ====== GLOBAL PARAMETERS ======

// iPod 4th gen internal dimensions (constraints)
ipod_width = 58;     // mm
ipod_height = 92;    // mm  
ipod_depth = 12;     // mm  TODO measure inside: case is the THICK 4G (40GB, ~18.8 mm outside, 8 mm hard drive)

// Component dimensions (parametric)
// RPi Zero 2 W
rpi_length = 65;     // mm (longer than ipod width - needs diagonal/overhang)
rpi_width = 30;      // mm
rpi_thickness = 5;   // mm including components
rpi_hole_spacing_x = 58; // mounting holes spacing
rpi_hole_spacing_y = 23;
rpi_hole_diameter = 2.75; // M2.5 holes

// Display - 2" Waveshare 320x240 (standard dimensions)
display_width = 60;    // mm (PCB width)
display_height = 30;   // mm (PCB height)  
display_thickness = 3; // mm (PCB + components)
display_screen_width = 49.5;  // actual screen area
display_screen_height = 37.1; // actual screen area

// Battery - LiPo 603450 (6.0 x 34 x 50 mm, ~1000 mAh)
battery_length = 50;   // mm
battery_width = 34;    // mm
battery_thickness = 6; // mm

// Seeed LiPo Rider Plus (106990290) - 25 x 41 mm per Seeed
// MEASURE: thickness incl. USB-C + switch, and mounting-hole inset
rider_length = 41;       // mm
rider_width = 25;        // mm
rider_thickness = 6;     // mm (with USB-C receptacle and slide switch) - verify
rider_hole_inset = 2.5;  // mm from board edge to hole centre - verify
rider_hole_diameter = 2.2; // M2

// Clickwheel connector
clickwheel_cable_width = 8;  // 8-pin flat cable
clickwheel_cable_space = 12; // space needed for connector

// Material thickness and tolerances
wall_thickness = 1.5;    // scaffold wall thickness
mounting_tolerance = 0.2; // clearance for components
hole_tolerance = 0.1;    // clearance for mounting holes

// Ventilation parameters
vent_hole_diameter = 3;   // mm
vent_pattern_spacing = 6; // mm between centers

// ====== DERIVED CALCULATIONS ======

// Calculate optimal layout positions
// RPi positioned diagonally to fit length > width
rpi_rotation = atan2(ipod_height - rpi_width - 4, ipod_width); // angle to fit diagonally
rpi_x_offset = 2; // slight offset from edge
rpi_y_offset = 10; // from bottom

// Display at top center
display_x = (ipod_width - display_width) / 2;
display_y = ipod_height - display_height - 2;
display_z = wall_thickness;

// Battery at bottom
battery_x = (ipod_width - battery_length) / 2;
battery_y = 2;
battery_z = wall_thickness;

// LiPo Rider Plus next to battery (keep power wires to the Pi short)
rider_x = 2;
rider_y = battery_y + battery_width + 2;
rider_z = wall_thickness;

// ====== MAIN SCAFFOLD STRUCTURE ======

module main_scaffold() {
    difference() {
        // Main outer frame
        cube([ipod_width, ipod_height, wall_thickness]);
        
        // Create component cutouts and mounting features
        translate([0, 0, -0.1]) {
            // Component clearance areas (subtract from base)
            component_clearances();
        }
    }
    
    // Add component mounting features
    component_mounts();
    
    // Add cable routing channels
    cable_routing();
    
    // Add structural ribs for strength
    structural_ribs();
}

// ====== COMPONENT CLEARANCES ======

module component_clearances() {
    // RPi clearance area (rotated)
    translate([rpi_x_offset + rpi_width/2, rpi_y_offset + rpi_length/2, 0])
    rotate([0, 0, rpi_rotation])
    translate([-rpi_width/2, -rpi_length/2, 0])
    cube([rpi_width + mounting_tolerance, 
          rpi_length + mounting_tolerance, 
          wall_thickness + 0.2]);
    
    // Display clearance  
    translate([display_x - mounting_tolerance/2, 
               display_y - mounting_tolerance/2, 0])
    cube([display_width + mounting_tolerance,
          display_height + mounting_tolerance,
          wall_thickness + 0.2]);
    
    // Battery clearance
    translate([battery_x - mounting_tolerance/2,
               battery_y - mounting_tolerance/2, 0])
    cube([battery_length + mounting_tolerance,
          battery_width + mounting_tolerance,
          wall_thickness + 0.2]);
    
    // LiPo Rider Plus clearance
    translate([rider_x - mounting_tolerance/2,
               rider_y - mounting_tolerance/2, 0])
    cube([rider_length + mounting_tolerance,
          rider_width + mounting_tolerance,
          wall_thickness + 0.2]);
          
    // Clickwheel cable area
    translate([ipod_width/2 - clickwheel_cable_space/2, 0, 0])
    cube([clickwheel_cable_space, 8, wall_thickness + 0.2]);
}

// ====== COMPONENT MOUNTING FEATURES ======

module component_mounts() {
    // RPi Zero 2 W mounting posts
    rpi_mounting_posts();
    
    // Display mounting clips
    display_mounting_clips();
    
    // Battery retention clips
    battery_retention_clips();
    
    // LiPo Rider Plus mounting posts
    rider_mounting_posts();
}

module rpi_mounting_posts() {
    translate([rpi_x_offset + rpi_width/2, rpi_y_offset + rpi_length/2, 0])
    rotate([0, 0, rpi_rotation])
    translate([-rpi_width/2, -rpi_length/2, 0]) {
        // 4 mounting posts for RPi
        for (x = [3, 3 + rpi_hole_spacing_x]) {
            for (y = [3.5, 3.5 + rpi_hole_spacing_y]) {
                translate([x, y, wall_thickness]) {
                    difference() {
                        cylinder(h = rpi_thickness + 1, d = 5);
                        translate([0, 0, 1])
                        cylinder(h = rpi_thickness + 1, d = rpi_hole_diameter + hole_tolerance);
                    }
                }
            }
        }
    }
}

module display_mounting_clips() {
    // Simple clip mounts for display PCB
    translate([display_x, display_y, wall_thickness]) {
        // Corner clips
        for (x = [0, display_width]) {
            for (y = [0, display_height]) {
                translate([x, y, 0]) {
                    difference() {
                        cube([4, 4, display_thickness + 0.5]);
                        translate([1, 1, -0.1])
                        cube([2, 2, display_thickness + 0.7]);
                    }
                }
            }
        }
    }
}

module battery_retention_clips() {
    // Side clips to hold battery in place
    translate([battery_x, battery_y, wall_thickness]) {
        // Left clip
        translate([-2, battery_width/2, 0]) {
            cube([2, 8, battery_thickness + 1]);
        }
        // Right clip  
        translate([battery_length, battery_width/2 - 4, 0]) {
            cube([2, 8, battery_thickness + 1]);
        }
    }
}

module rider_mounting_posts() {
    // Short standoffs under the LiPo Rider Plus' 4 corner holes.
    // Posts are low (board sits on them); the solder pads on the back stay clear.
    post_h = 2;
    translate([rider_x, rider_y, wall_thickness]) {
        for (x = [rider_hole_inset, rider_length - rider_hole_inset]) {
            for (y = [rider_hole_inset, rider_width - rider_hole_inset]) {
                translate([x, y, 0]) {
                    difference() {
                        cylinder(h = post_h, d = 4);
                        cylinder(h = post_h + 0.1, d = rider_hole_diameter);
                    }
                }
            }
        }
    }
}

// ====== VENTILATION SYSTEM ======

module ventilation_holes() {
    // Ventilation holes near RPi area for heat dissipation
    translate([rpi_x_offset + rpi_width/2, rpi_y_offset + rpi_length/2, -0.1])
    rotate([0, 0, rpi_rotation])
    translate([-rpi_width/2, -rpi_length/2, 0]) {
        // Grid of vent holes over RPi CPU area
        for (x = [10:vent_pattern_spacing:rpi_width-10]) {
            for (y = [15:vent_pattern_spacing:rpi_length-15]) {
                translate([x, y, 0])
                cylinder(h = wall_thickness + 0.2, d = vent_hole_diameter);
            }
        }
    }
}

// ====== CABLE ROUTING ======

module cable_routing() {
    // Channels for cable management
    
    // Display to RPi cable channel
    translate([display_x + display_width/2 - 1, display_y, wall_thickness])
    cube([2, 15, 1.5]); // shallow channel
    
    // Power routing from LiPo Rider Plus to the Pi (keep short)
    translate([rider_x + rider_length/2 - 1, rider_y, wall_thickness])
    cube([2, 20, 1.5]);
    
    // Clickwheel cable routing to RPi
    translate([ipod_width/2 - 1, 0, wall_thickness])
    cube([2, rpi_y_offset, 1.5]);
}

// ====== STRUCTURAL RIBS ======

module structural_ribs() {
    // Add thin ribs for structural strength without blocking airflow
    
    // Horizontal support ribs
    for (y = [20, 45, 70]) {
        translate([5, y, wall_thickness]) {
            difference() {
                cube([ipod_width - 10, 1, 3]);
                // Cut holes in ribs for cable pass-through
                for (x = [15:12:ipod_width-15]) {
                    translate([x, -0.1, 1])
                    cube([4, 1.2, 2]);
                }
            }
        }
    }
}

// ====== ASSEMBLY ======

module hackp0d_scaffold() {
    difference() {
        main_scaffold();
        // Cut ventilation holes
        ventilation_holes();
    }
}

// ====== RENDER ======

// Main scaffold
hackp0d_scaffold();

// Optional: Show component outlines for visualization (comment out for printing)
%show_component_outlines();

module show_component_outlines() {
    // Translucent component representations for design verification
    
    // RPi Zero 2 W
    translate([rpi_x_offset + rpi_width/2, rpi_y_offset + rpi_length/2, wall_thickness + 1])
    rotate([0, 0, rpi_rotation])
    translate([-rpi_width/2, -rpi_length/2, 0])
    color("green", 0.3) cube([rpi_width, rpi_length, rpi_thickness]);
    
    // Display
    translate([display_x, display_y, wall_thickness + 1])
    color("blue", 0.3) cube([display_width, display_height, display_thickness]);
    
    // Battery
    translate([battery_x, battery_y, wall_thickness + 1])
    color("red", 0.3) cube([battery_length, battery_width, battery_thickness]);
    
    // LiPo Rider Plus
    translate([rider_x, rider_y, wall_thickness + 1])
    color("purple", 0.3) cube([rider_length, rider_width, rider_thickness]);
}

// ====== PRINT PARAMETERS ======
/*
 * RECOMMENDED PRINT SETTINGS:
 * - Layer height: 0.2mm
 * - Infill: 20-30%
 * - Material: PLA or PETG
 * - Supports: None needed if designed correctly
 * - Print orientation: Flat on build plate
 * - Print speed: 50-60mm/s
 */