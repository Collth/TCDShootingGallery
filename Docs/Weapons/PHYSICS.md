# Weapons System — The Physics

This page explains, in plain words, how bullets fly and how guns kick in this project. It is written so it can go straight into a report. Every number here is the value actually used by the game.

**Implementation:**
- Ballistics: `Content/Weapons/Blueprints/BP_BallisticsManager`.
- Recoil: `AC_WeaponSystem` (`ApplyRecoil`, `UpdateRecoil`).
- Per-gun numbers: `DT_Weapons`.

**Units:** Unreal works in centimetres. The data table stores real-world units (m/s, g, mm, m, kg), and the code converts them.

---

## 1. Bullet flight (external ballistics)

### Forces on the bullet
After it leaves the barrel, only two forces act on a bullet:

1. **Gravity** pulls it down at *g* = 9.8 m/s² (Unreal: −980 cm/s²).
2. **Air drag** pushes against its motion. Drag grows with the **square** of speed, so a fast bullet slows down quickly at first and more gently later.

The drag acceleration is

  **a_drag = −k · |v| · v**

where *v* is the velocity vector and |v| its speed. The constant *k* bundles together everything about the bullet and the air:

  **k = ½ · ρ · C_d · A / m**

| Symbol | Meaning | Value |
|---|---|---|
| ρ | Air density | 1.225 kg/m³ (sea level, 15 °C) |
| C_d | Drag coefficient: how "slippery" the bullet shape is | 0.20 – 0.47, per gun |
| A | Frontal area of the bullet = π·(d/2)² | From the bullet diameter |
| m | Bullet mass | Per gun |

A heavy, narrow, pointed bullet (the sniper's 10 g, 7.82 mm, C_d 0.20) has a small *k* and keeps its speed. A light, blunt shotgun pellet has a large *k* and slows down fast.

So the total acceleration is **a = (0, 0, −g) − k·|v|·v**.

### Integration: how the computer moves the bullet
There is no exact formula for this motion once drag is included, so the game steps it forward in tiny time slices. It uses **semi-implicit (symplectic) Euler** with a **fixed step of h = 1/240 s**:

  v_new = v + a(v)·h
  p_new = p + v_new·h        ← uses the *new* velocity, which is what makes it "semi-implicit"

- **Why semi-implicit Euler:** it is as cheap as plain Euler, but far more stable for long flights, and it doesn't slowly gain energy.
- **Why a fixed step:** the result doesn't depend on the frame rate. The manager stores up frame time and runs as many 1/240 s steps as fit, at most 12 per frame, so a slow frame can't freeze the game.
- **Hit detection:** every step does a line trace from p to p_new. A bullet can never tunnel through a wall, even at 940 m/s (that is 3.9 m per step).
- **Expiry:** a bullet is removed after **3 s** of flight or **1500 m** of travel, or when it hits something it doesn't ricochet off.
- **Memory:**
  - Bullets aren't actors. They are entries in arrays with **150 slots**, so firing costs almost nothing.
  - When all 150 are live, the oldest is overwritten.

### Zeroing (why the sight is a little above the barrel's line)
A real sight is adjusted ("zeroed") so the bullet lands exactly on the crosshair at one chosen distance.

| Guns | Zero distance |
|---|---|
| Pistol, Revolver, SMG, Shotgun | 25 m |
| AR, Bullpup | 50 m |
| Sniper | 100 m |

**How the game zeroes each shot:**
1. The manager (`ComputeZeroAngle`) flies a test bullet with the same physics, starting perfectly flat, out to the zero distance.
2. It measures how far that bullet fell (*drop*).
3. It tilts the real shot up by **θ = atan(drop / distance)**.

The result:
- Closer than the zero distance, the bullet hits very slightly high.
- At the zero distance it hits the crosshair.
- Beyond it, it falls further and further below.

### Damage falls off with speed
A bullet's energy is proportional to v², so damage is scaled by the square of how much speed it still has, with a floor:

  **damage = base damage × max( (v_impact / v_muzzle)², 0.3 )**  (× 2 on a weak point)

A rifle bullet at 300 m still has about 75 % of its speed, so it does about 57 % of its damage. A bullet never does less than 30 %.

### Arcade mode
- **Toggle:** B, or `SetBallisticsMode("Arcade")`.
- **What it does:** multiplies every muzzle velocity by **0.25**. Bullets are slow enough to see and drop a lot, which feels "gamey" indoors.
- **Zeroing:** recalculated for the slower speed, so the crosshair is still correct at the zero distance.
- **Realistic** (default) uses true velocities.

---

## 2. Ricochet

When a bullet hits a surface, it **bounces** instead of stopping only if **all** of these are true:

1. The surface is metal: its physical material is `PM_Metal`, **or** the actor or component has the tag `Metal`.
2. The **grazing angle** between the bullet's path and the surface is **under 35°**. A glancing blow bounces; a square hit doesn't.
3. The bullet has bounced **fewer than 2** times.

**On a bounce:**
- The velocity is mirrored about the surface (angle in = angle out).
- The bullet keeps **60 %** of its speed.
- A ricochet sound plays (`ric_metal-1`).
- The bullet is marked so that anything it hits later reports `bWasRicochet = true`.
- Because the bullet has lost speed, its damage is also lower (v² rule above).

---

## 3. Recoil (conservation of momentum)

### The impulse
When a gun fires, the bullet and the expanding gas fly forward, and by conservation of momentum the gun is pushed backward with the same momentum:

  **p = m_bullet × v_muzzle × pellets × propellant factor**

- **Propellant factor (1.3 – 1.7):** the powder gas leaving the barrel also carries momentum, typically 30–70 % extra. Rifles burn more powder, so their factor is higher.

The gun's rearward speed is that momentum divided by the gun's mass:

  **v_recoil = p / M_gun**

So a light pistol firing a slow bullet can kick *harder* than a heavy rifle firing a fast one. That matches real guns.

### Turning it into camera kick
Each gun has a `RecoilPitch` (upward degrees per m/s of recoil speed) and a random sideways range `[RecoilYawMin, RecoilYawMax]`:

  pitch kick = RecoilPitch × v_recoil × RecoilScale
  yaw kick  = random(YawMin, YawMax) × v_recoil × RecoilScale

### Recovering with a spring
After the kick, the camera returns toward where you were aiming. It is driven by a **damped spring**:

  x'' = −ω²·x − 2ζω·x'

- *x* is how much recoil hasn't been recovered yet.
- **ω = 11 rad/s:** stiffness, giving about 0.3–0.4 s to settle.
- **ζ = 0.9:** just below "critically damped", so it comes back quickly with no visible overshoot.

The spring **only restores what the player hasn't already pulled down.** If you drag the mouse down to fight the recoil, that amount is taken off the remaining offset, so the view never sinks below your original aim. A PIE test confirmed the pitch returns exactly to its starting value.

### Viewmodel kick
- The gun and arms also jolt backwards, by an amount proportional to v_recoil (`KickPerSpeed`).
- This uses its own spring.
- It is only visible in hands mode; the camera kick always applies.

### Spread bloom
- **First shot:** perfectly on the intended line, apart from the gun's built-in `SpreadAngle` (e.g. shotgun pellets).
- **Each shot after that:** adds `SpreadBloomPerShot` degrees, up to `MaxSpread`.
- **Recovery:** the spread decays at **6 °/s** when you stop firing.
- **How it is applied:** shots are randomised inside a cone of half-angle (SpreadAngle + CurrentSpread)/2.
- **In practice:** short controlled bursts stay accurate, while holding the trigger sprays.

---

## 4. Shell casings and tracers (visual physics)

- **Shells:**
  - Each one is a physics-simulated brass cylinder, thrown out of the gun.
  - It plays a drop sound **once** on its first impact and disappears after 5 s.
  - At most 30 exist at once; the oldest is recycled.
  - The shotgun and sniper eject only when they cycle (pump or bolt), shortly after the shot.
- **Tracers:**
  - A thin glowing cylinder drawn along the bullet's *actual* curved path, between its last two positions.
  - All tracers are instances of **one** instanced mesh, so 150 tracers cost one draw call.
  - Hidden for the first 3 m so they don't flash in your face.

---

## 5. Measured drop

**Method:** I ran a Python simulation of exactly the same equations (same integrator, h = 1/240 s, same *k*, same zeroing method) on 2026-12-01.

**Column guide:**
- **Below bore:** drop relative to the barrel's line, with the barrel pointed perfectly flat.
- **vs sight:** where the bullet lands relative to the crosshair with the gun zeroed. Negative = below.
- **Damage %:** the v² damage rule at that range.

### Realistic mode
| Gun (zero) | Range | Drop below bore | vs sight (zeroed) | Time of flight | Impact speed | Damage % |
|---|---|---|---|---|---|---|
| AR (50 m) | 100 m | 6.2 cm | −2.7 cm | 0.112 s | 856 m/s | 83 % |
| AR (50 m) | 300 m | 62.3 cm | −51.7 cm | 0.371 s | 709 m/s | 57 % |
| Sniper (100 m) | 100 m | 7.8 cm | +0.2 cm | 0.125 s | 800 m/s | 89 % |
| Sniper (100 m) | 300 m | 70.2 cm | −46.9 cm | 0.387 s | 712 m/s | 70 % |

The sniper is "on" at 100 m. At 300 m you aim about half a metre high (roughly one target's height).

### Arcade mode (velocity × 0.25)
| Gun (zero) | Range | Drop below bore | vs sight (zeroed) | Time of flight |
|---|---|---|---|---|
| AR (50 m) | 100 m | 97.1 cm | −48.8 cm | 0.450 s |
| AR (50 m) | 300 m | 976.5 cm | −832.5 cm | 1.475 s |
| Sniper (100 m) | 100 m | 115.2 cm | +0.6 cm | 0.487 s |
| Sniper (100 m) | 300 m | 1108.0 cm | −762.3 cm | 1.546 s |

**In-game check:** a pistol shot at a target 15 m away landed at the predicted point.

---

## 6. Per-gun numbers (from DT_Weapons)

### Ballistics
| Gun | Muzzle velocity (m/s) | Bullet mass (g) | Diameter (mm) | C_d | Zero (m) | k (1/m) |
|---|---|---|---|---|---|---|
| Pistol | 375 | 8 | 9.0 | 0.30 | 25 | 0.00146 |
| Revolver | 440 | 10 | 9.1 | 0.30 | 25 | 0.00120 |
| AR | 940 | 4 | 5.56 | 0.25 | 50 | 0.00093 |
| SMG | 400 | 8 | 9.0 | 0.30 | 25 | 0.00146 |
| Bullpup | 920 | 4 | 5.56 | 0.25 | 50 | 0.00093 |
| Shotgun (8 pellets) | 400 | 3.5 | 8.4 | 0.47 | 25 | 0.00456 |
| Sniper | 850 | 10 | 7.82 | 0.20 | 100 | 0.00059 |

### Recoil
| Gun | Gun mass (kg) | Propellant factor | Momentum p (kg·m/s) | Recoil speed (m/s) | RecoilPitch | Pitch kick | Yaw range | Bloom/shot | Max spread |
|---|---|---|---|---|---|---|---|---|---|
| Pistol | 0.9 | 1.30 | 3.90 | 4.33 | 0.40 | 1.73° | −1.30° … +1.30° | 0.6° | 3° |
| Revolver | 1.2 | 1.35 | 5.94 | 4.95 | 0.50 | 2.48° | −1.98° … +2.48° | 1.0° | 4° |
| AR | 3.4 | 1.60 | 6.02 | 1.77 | 0.40 | 0.71° | −0.44° … +0.62° | 0.3° | 3.5° |
| SMG | 2.5 | 1.30 | 4.16 | 1.66 | 0.35 | 0.58° | −0.58° … +0.58° | 0.35° | 4° |
| Bullpup | 3.6 | 1.60 | 5.89 | 1.64 | 0.40 | 0.65° | −0.33° … +0.49° | 0.25° | 3° |
| Shotgun | 3.5 | 1.40 | 15.68 | 4.48 | 0.70 | 3.14° | −2.69° … +2.69° | 0 | 6° |
| Sniper | 6.5 | 1.70 | 14.45 | 2.22 | 1.20 | 2.67° | −0.67° … +0.67° | 1.5° | 5° |

**What the table shows:**
- The handguns and shotgun kick hardest relative to their weight.
- The assault rifles' heavy bodies soak up a light 5.56 mm bullet, which is why they are controllable in full-auto.
- The sniper has a big momentum but a heavy gun, so it gets a strong single kick and the largest bloom (you aren't meant to fire it fast).

### Other stats
| Gun | Damage | FireRate | Mag | Reload (s) | Auto | Eject on cycle |
|---|---|---|---|---|---|---|
| Pistol | 25 | 4 | 12 | 1.2 | no | no |
| Revolver | 55 | 1.5 | 6 | 2.2 | no | no |
| AR | 15 | 10 | 30 | 2.0 | yes | no |
| SMG | 12 | 14 | 35 | 1.8 | yes | no |
| Bullpup | 20 | 3 (burst) | 30 | 2.0 | burst | no |
| Shotgun | 12 × 8 pellets | 1.1 | 6 | 0.55 per shell | no | yes (pump) |
| Sniper | 100 | 0.8 | 5 | 3.0 | no | yes (bolt) |

---

## 7. Simplifications (say these in the report)

- **No wind.** There is also no spin drift or Coriolis effect.
- **Constant air density and drag coefficient.**
  - Real C_d changes with speed, especially near the speed of sound.
  - Real ballistic tables use G1/G7 drag curves; this model uses one constant per bullet.
- **Damage rule:** the v² rule is a game-design stand-in for energy, not a wound model.
- **Recoil is applied to the camera as angles.** The gun isn't a physically simulated rigid body.
- **Ricochet:** a simple mirror reflection with a fixed speed loss. There is no penetration.


---

## 8. Recoil scale (final tuning)

The physics above gives the *shape* of recoil: pistol and shotgun kick hard, assault rifles kick little. In play it felt too weak, so a single global multiplier **RecoilScale = 2.5** is applied to the angles.

The final pitch kick per shot is **2.5 × RecoilPitch × v_recoil × (0.7 if aiming) × (0.75 with a grip)**.

| Gun | Kick per shot |
|---|---|
| Pistol | ≈ 4.3° |
| Revolver | ≈ 6.2° |
| AR | ≈ 1.8° |
| SMG | ≈ 0.8° (RecoilPitch lowered to 0.2 for fast, small kicks) |
| Bullpup | ≈ 1.6° |
| Shotgun | ≈ 7.9° |
| Sniper | ≈ 6.7° |

- **Spring:** stiffness was lowered to ω = 9 rad/s (ζ = 0.9) so the return is visible.
- **Gun kick:** the gun model moves back (1.2 cm per m/s of recoil speed) and pitches up (1.2° per m/s). This uses its own fast decay (≈ 12 /s).

## 9. Weapon movement (sway, bob, drift)

All gun-model motion goes through **one spring-damper per axis**:

  a = K·(target − x) − D·v   (K = SwayStiff = 120, D = SwayDamp = 18)
  v ← v + a·Δt ;  x ← x + v·Δt   (Δt clamped to 0.02 s for stability)

- **Damping:** ζ = D / (2√K) ≈ 0.82, slightly underdamped, so the gun settles with a small natural overshoot.
- **Δt clamp:** without it, explicit integration is unstable at low frame rates (Δt·√K > 2).

The *target* offset is the sum of the effects below. It is in the gun's camera-space frame (y = right, z = up, in cm) plus three small rotations.

**Walk bob (Lissajous figure-8)**
- Phase advances with speed: φ += Δt · BobFreq · (s / 600) · √m, where s is ground speed in cm/s and m = clamp(3 kg / GunMass, 0.6, 1.3). Heavier guns bob slower.
- Amplitude: A = BobAmp · clamp(s/600, 0, 1.5) · m · (1 − 0.7·AimAlpha), only while on the ground.
- Offset: y = A·sin(2πφ), z = ½A·sin(4πφ). Vertical motion runs at twice the step frequency, which traces a figure-8.

**Look sway and inertia**
- From the view's angular rate ω (deg/s, yaw and pitch): lag = LookSwayAmt · (1 − 0.7·AimAlpha) / m.
- Heavier guns (smaller m) lag more.
- Position: y = clamp(−0.01·lag·ω_yaw, ±1.5 cm), z = clamp(−0.01·lag·ω_pitch, ±1.5 cm).
- Rotation: yaw ∝ −0.02·lag·ω_yaw, pitch ∝ −0.02·lag·ω_pitch, roll ∝ +0.03·lag·ω_yaw (the gun banks into the turn).
- The spring then pulls it back when the turning stops.

**Jump and landing**
- **Take-off:** an impulse of −25 cm/s is added to the vertical spring velocity (a small dip).
- **Landing:** an impulse of −min(LandJolt · |v_fall|, 80) cm/s (LandJolt = 0.06), so a 500 cm/s fall gives a 30 cm/s jolt.

**Idle breathing:** when standing still, BreathAmp = 0.15 cm, with vertical sin(1.2 t) and sideways ½·sin(0.6 t). It fades out as speed rises (×(1 − s/200)).

**Scoped drift (aim, not just the model)**
- While aiming a 2-4x/4-8x scope, the *view* drifts on a slow Lissajous path:
  - yaw = A·sin(0.5 t)
  - pitch = ½A·sin(1.0 t)
  - A = ScopeSwayAmp = 0.35°
- Only the *change* in drift is added to the control rotation each frame, so the player can still aim freely.
- **Holding breath (Left Shift):** A → 0.1×A for up to HoldBreathTime = 3 s.
- **After 3 s:** the player is "out of breath", so A → 2.2×A until Shift is released and the timer drains back to 0.
- A is eased with an exponential interpolation (rate 3/s) so changes never snap.

**ADS:** walk bob and look sway are multiplied by (1 − 0.7·AimAlpha), a 70% reduction when fully aimed.

## 10. Scopes: magnification and drop marks

**Magnification**
- The lens is a 4 cm disc about 12 cm from the eye. It covers α ≈ 2·atan(2/12) ≈ 19° of the view.
- A scope of magnification M must show the world at M× size, so its capture camera uses FOV ≈ PiPBaseFOV / M (PiPBaseFOV = 16°):
  - 2x → 8°, 4x → 4°, 6x → 2.7°, 8x → 2°.
- The main camera zooms only 1.25× while scoped (FOV = 2·atan(tan(FOV₀/2)/1.25)), so the world around the scope stays natural.
- The 1.5x sight has no render target: the main camera zooms to 1.5× (same formula), the scope model is hidden and a dot crosshair is shown, like a red dot.

**Drop marks**
- For distances D = 100, 200, 300 m, the manager flies a test bullet with the gun's real zero angle and measures how far below the line of sight it is at D.
- Drop angle: δ = atan(−z(D) / D).
- On the lens, a mark is drawn at UV offset u = tan(δ) / (2·tan(FOV_cap / 2)) below the centre (hidden if it falls outside the lens).
- So the marks move when you zoom, change gun, or switch between Arcade and Realistic (Arcade's 4× slower bullets drop about 16× more).

**Capture cost**
- 512×512 render target.
- Captures only while aiming a scope (`bCaptureEveryFrame` toggled), with Lumen GI/reflections, AO, bloom, motion blur, SSR and lens flares off.
- Sky, atmosphere, fog and eye adaptation stay on, so the outdoor view matches the main camera.
- Outside of aiming, the cost is zero.
