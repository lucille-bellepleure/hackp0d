# HACKP0D 3D SCAFFOLD

Een parametrisch OpenSCAD ontwerp voor een interne scaffold/frame voor de hackp0d (iPod 4th generatie modificatie).

## 📐 Ontwerp Specificaties

### iPod 4th Gen Interne Ruimte
- **Breedte:** 58mm
- **Hoogte:** 92mm  
- **Diepte:** 12mm

### Componenten Layout

#### 1. Raspberry Pi Zero 2 W
- **Afmetingen:** 65×30×5mm
- **Positie:** Diagonaal geplaatst (65mm > 58mm iPod breedte)
- **Rotatie:** Automatisch berekend voor optimale fit
- **Mounting:** 4× M2.5 mounting posts met juiste spacing
- **Ventilatie:** Grid van 3mm gaten voor warmteafvoer

#### 2. Display - 2" Waveshare 320×240
- **PCB Afmetingen:** 60×30×3mm
- **Actieve Area:** 49.5×37.1mm
- **Positie:** Bovenaan gecentreerd
- **Mounting:** Corner clips voor PCB bevestiging

#### 3. LiPo Batterij
- **Type:** 603450 (~1000 mAh)
- **Afmetingen:** 50×34×6mm (parametrisch instelbaar)
- **Positie:** Onderaan gecentreerd
- **Mounting:** Zijdelingse retention clips

#### 4. Seeed LiPo Rider Plus
- **Afmetingen:** 41×25mm, ~6mm hoog met USB-C (dikte en gat-positie nog nameten)
- **Positie:** Naast batterij
- **Mounting:** 4× M2 corner posts

#### 5. Clickwheel Connector
- **Cable:** 8-pin flat cable
- **Space:** 12mm breed aan onderkant
- **Routing:** Dedicated kanaal naar RPi

## 🔧 Ontwerp Features

### Parametrisch Systeem
Alle afmetingen zijn variabelen die eenvoudig aangepast kunnen worden:
```scad
// Component dimensions (parametric)
rpi_length = 65;        // mm
battery_length = 50;    // mm
display_width = 60;     // mm
// etc...
```

### Mounting Systemen
- **RPi Zero:** 4× mounting posts met M2.5 gaten
- **Display:** Corner clip systeem voor PCB
- **Batterij:** Side retention clips
- **LiPo Rider Plus:** 4× lage M2 standoffs (2mm)

### Ventilatie Systeem
- Grid van 3mm ventilatie gaten boven CPU gebied van RPi
- 6mm spacing tussen gaten voor optimale airflow
- Automatisch gepositioneerd ook bij RPi rotatie

### Kabel Management
- **Display → RPi:** Dedicated routing kanaal
- **Power routing:** Van LiPo Rider Plus naar de Pi (kort houden)  
- **Clickwheel:** Routing kanaal van connector naar RPi
- **Structural ribs:** Met cable pass-through gaten

### Structurele Integriteit
- **Wall thickness:** 1.5mm voor sterkte vs gewicht
- **Structural ribs:** Horizontale ribs met cable cutouts
- **Material efficient:** Minimaal materiaalgebruik

## 🎯 Slimme Oplossingen

### Diagonale RPi Plaatsing
```scad
rpi_rotation = atan2(ipod_height - rpi_width - 4, ipod_width);
```
Automatische berekening van optimale rotatie hoek om 65mm board in 58mm breedte te laten passen.

### Component Clearances
Alle componenten hebben parametrische toleranties:
```scad
mounting_tolerance = 0.2;  // clearance voor componenten
hole_tolerance = 0.1;      // clearance voor mounting holes
```

### Adaptief Ventilatie
Ventilatie gaten volgen automatisch de RPi positie, ook bij rotatie.

## 📦 Print Instellingen

### Aanbevolen Settings
- **Layer height:** 0.2mm
- **Infill:** 20-30%
- **Material:** PLA of PETG
- **Supports:** Geen nodig
- **Orientatie:** Plat op build plate
- **Print speed:** 50-60mm/s

### Print Overwegingen
- Ontworpen voor printing zonder supports
- Alle overhangs zijn ≤45° voor goede kwaliteit
- Mounting holes zijn gericht voor optimale dimensionale accuratesse

## 🔧 Gebruik

### OpenSCAD Workflow
1. Open `scaffold.scad` in OpenSCAD
2. Pas parameters aan bovenaan bestand indien nodig
3. Gebruik F5 voor preview, F6 voor render
4. Exporteer als STL voor 3D printing

### Customization
Alle belangrijke afmetingen staan als variabelen bovenaan:
```scad
// ====== GLOBAL PARAMETERS ======
ipod_width = 58;     // mm
ipod_height = 92;    // mm  
ipod_depth = 12;     // mm

// Component dimensions (parametric)
rpi_length = 65;     // mm
battery_length = 50; // mm
// etc...
```

### Visualisatie
Uncomment de `%show_component_outlines();` regel voor translucente component visualisatie tijdens design.

## 🎨 Design Filosofie

- **Parametrisch:** Alles instelbaar voor verschillende configuraties
- **Praktisch:** Echt 3D printbaar zonder supports
- **Efficiënt:** Minimaal materiaal, maximale functionaliteit  
- **Modulair:** Component mounting systemen onafhankelijk aanpasbaar
- **Future-proof:** Eenvoudig aan te passen voor nieuwe componenten

## 📋 Component Checklist

- [x] RPi Zero 2 W - diagonale mounting met ventilatie
- [x] 2" Waveshare Display - corner clip mounting
- [x] LiPo Batterij - side retention systeem
- [x] Seeed LiPo Rider Plus - 4-point mounting
- [x] Clickwheel connector - dedicated cable space
- [x] Kabel routing kanalen
- [x] Structurele ribs voor sterkte
- [x] Ventilatie systeem voor Pi cooling

## 🚀 Volgende Stappen

1. **Print & Test:** STL exporteren en test print maken
2. **Component Fit:** Dry-fit alle echte componenten
3. **Iterate:** Eventuele tolerantie aanpassingen
4. **Integration:** Test in echte iPod shell
5. **Assembly Guide:** Gedetailleerde montage instructies

Dit ontwerp balanceert functionaliteit, printability en aanpasbaarheid voor een praktische hackp0d internal scaffold!