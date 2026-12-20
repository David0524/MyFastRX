# Shared end card (Video 1 and Video 2)

`endcard.html` is laid out in code from the brief's exact copy.
- **Spacing:** a fixed vertical rhythm. The stack is centred in each format's safe zone, and the disclaimer is pinned to the safe zone's bottom edge with balanced line breaks.
- **9:16:** the two vials stand large in the bottom area, outside the text safe zone, as a decorative product shot.
- **4:5 and 1:1:** the vials sit next to their prices.
- **Logo:** the official logo file, unmodified. The card ground is #F7F7F7, the logo's own background.
- **Vials:** the Blender Cycles renders on a transparent background, passed in as `?sema=<png>&tirz=<png>`. Without them it shows dashed placeholders.

Render a still: `NODE_PATH=$(npm root -g) node shot.mjs 9x16 out.png [t] [sema.png] [tirz.png]`. `t` is seconds into the build-in; 9 means complete.
