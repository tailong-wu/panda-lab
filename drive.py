"""Radial joystick acceleration in simulation time, shared by both sticks."""
from math import hypot
import numpy as np

DEAD_ZONE = .08
FULL_RAMP = .08  # seconds to full command at maximum deflection
FINE = .22


class StickDrive:
    def __init__(self):
        self.velocity = np.zeros(5)

    def clear(self):
        self.velocity.fill(0.)

    def sample(self, axes, dt, fine=False):
        scale = FINE if fine else 1.
        self.velocity[2] = axes[2] * scale  # triggers remain proportional
        for i in (0, 3):
            request = axes[i:i+2]
            velocity = self.velocity[i:i+2]
            radius = hypot(*request)
            if radius <= DEAD_ZONE:
                # Stop advancing the IK target. The arm still has physical inertia.
                velocity.fill(0.)
                continue
            travel = (min(radius, 1.) - DEAD_ZONE) / (1. - DEAD_ZONE)
            direction = request / radius
            speed_limit = scale * travel**1.55
            increment = scale * travel**1.8 * dt / FULL_RAMP
            # Discard velocity perpendicular to the new direction. This also
            # prevents a reversal from borrowing speed from the old heading.
            along = max(0., float(velocity @ direction))
            velocity[:] = direction * min(speed_limit, along + increment)
        return self.velocity

    def levels(self):
        return [round(100 * hypot(*self.velocity[i:i+2]), 1) for i in (0, 3)]
