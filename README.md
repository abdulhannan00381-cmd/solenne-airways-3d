# Solenne Airways 3D

Sit in your seat before you book it. A flight booking demo where the whole aircraft is one real-time 3D scene: open the roof, pick a cabin, fly to a seat, look out of its window, then book it.

Live demo: https://aero-ticket.abdulhannan.site

Built with Next.js, React, TypeScript and Three.js (React Three Fiber). Solenne Airways is a made-up airline.

## Run

    npm install
    npm run dev        # http://localhost:4310
    npm run typecheck
    npm run build      # static site in out/

## Features
- Closed aircraft above the clouds, with a roof that lifts off in sections
- Business, premium economy and economy cabins, with free and taken seats
- A view from the seat, a window view, and a flight from one seat to another
- Trip search, passenger details, demo checkout, boarding pass, check-in and cancel
- A staff page for flight status and blocked seats (sample data, no login)

## Layout
- `app/`, `components/`: page and interface
- `lib/scene/`: 3D scene, camera and roof movement
- `lib/booking.ts`, `lib/cabins.ts`: routes, prices, seats and bookings
- `public/3d/`: aircraft, cabin and sky files
- `tools/`: Python and Blender scripts that make the models, baked light and clouds, plus the video recorder

## Limits
This is a demo. There is no server and no payment, no card details are asked for, and bookings stay in the browser tab.
