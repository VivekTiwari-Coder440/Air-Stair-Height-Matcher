# IBM Bob Usage Guide - Air Stair Height Matcher

This document explains how **IBM Bob** assisted in building the **Air Stair Height Matcher** application using Pygame.

## 1. Role & Persona Definition
IBM Bob acted as a **Senior Pygame Developer** specializing in vertical coordinate alignment, slider-driven sprite scaling, and clearance validation loops in Pygame.

## 2. Prompt Engineering Strategy
* **Vertical Alignment Logic:** Instructed Bob to calculate the vertical pixel offset between the mobile stair platform top step and the aircraft cabin door sill.
* **Pygame Rendering Loop:** Maintained a responsive 60fps game loop rendering the side-view aircraft and boarding stair truck.

## 3. Iterative Refinement & Collaboration Workflow
1. **Pygame Window Setup:** Initialized an apron side-view canvas workspace.
2. **Stair Sprite Animation:** Programmed height sliders to extend/retract stair steps smoothly.
3. **Alignment Validation:** Added success confirmation highlights when platform height matches door sill elevation within 5 pixels.

## 4. Verification & Testing
Tested height adjustment limits and verified alignment success trigger accuracy.