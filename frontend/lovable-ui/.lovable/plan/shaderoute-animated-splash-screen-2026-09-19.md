# ShadeRoute animated splash screen

## Goal
Add a cute, polished opening screen that shows “ShadeRoute” for five seconds, then smoothly reveals the existing app.

## What I’ll build
- A full-screen branded splash layered above the current app, so loading can continue behind it.
- A playful animated route motif with a bouncing leaf, dotted travel path, sun, and small city shapes.
- Animated “ShadeRoute” lettering and a short climate-smart navigation tagline.
- A smooth fade-and-scale exit exactly five seconds after the screen appears.
- Reduced-motion support so accessibility settings get a calm version while keeping the same timing.

## Technical details
- Create a focused splash component using the app’s existing React animation library and icon set.
- Mount it at the top-level app screen and remove it from the page after its exit animation finishes.
- Add semantic splash colors and animation styles to the existing design system stylesheet.
- Keep all current navigation, map, route, and mobile-app behavior unchanged.
- Verify the splash and transition at a phone viewport, including console errors and the final revealed screen.
