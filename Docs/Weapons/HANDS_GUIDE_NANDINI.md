# Hands guide: putting the guns in your characters' hands

This is for Nandini's male and female first-person characters. The guide assumes they already have arms and hands posed to hold a gun.

The weapon system currently runs in **camera mode**: the guns hang on a small rig in front of the camera. When your characters arrive, switch to **hand mode**, which attaches the guns to `hand_r`. Your character keeps its own arm animation.

There are two separate switches on the `WeaponSystem` component:

| Flag | What it does | Set it to |
|---|---|---|
| `bAttachToHand` | Guns attach to the hand (socket or `hand_r`) instead of the camera rig | **true** |
| `bDriveArmsAnimation` | Replaces your AnimBP with our `ABP_WeaponArms` (pistol/rifle idle, montage slot, left-hand IK) | **false** (your arms are already posed) |

## 1. Add the weapon system

1. Open each character Blueprint → **Add Component** → `AC_WeaponSystem`. Name it `WeaponSystem`.
2. Remove any other gun or weapon component or child actor, so two systems don't fight over input.
3. The character needs a `CameraComponent` and must be possessed by a PlayerController.
4. Tag the visible arms `SkeletalMeshComponent` with **`WeaponArms`** (Details → Component Tags). Without the tag, the system uses whatever component the camera is attached to.
5. **Crouch (optional):** CharacterMovement → Nav Agent Props → **Can Crouch** = true. Crouch is driven by `IA_Crouch`; you don't need any graph.

## 2. Check the skeleton

- Open the arms mesh's Skeleton. It must have `hand_r`. `hand_l` and `lowerarm_l` are also needed if you want left-hand IK.
- These are the UE5 mannequin bone names. With a different skeleton, set `HandBone` on the component to your right-hand bone name.

## 3. Add the two hand sockets

1. In the Skeleton editor, right-click `hand_r` → **Add Socket**. Create **`WeaponSocket_Pistol`** and **`WeaponSocket_Rifle`**.
2. Right-click each socket → **Add Preview Asset** → pick a gun mesh:
   - `Content/Weapons/Meshes/Guns/Pistol_1` for the pistol socket;
   - `AssaultRifle_1` for the rifle socket.
3. Move and rotate the socket until the grip sits in the palm, the barrel points forward along the arm's aim, and the trigger finger is on the trigger.
4. Save the Skeleton.
5. On the `WeaponSystem` component, set `PistolSocketOffset` and `RifleSocketOffset` to **identity** (location 0, rotation 0). The current values are a rough fallback for attaching to `hand_r` without sockets.

Category routing: Pistol and Revolver use `WeaponSocket_Pistol`; the other five guns use `WeaponSocket_Rifle` (the `WeaponCategory` column in `DT_Weapons`).

## 4. Turn hand mode on

On each character's `WeaponSystem` component:
- `bAttachToHand = true`
- `bDriveArmsAnimation = false`

## 5. Fine-tune each gun

Open `Content/Weapons/Data/DT_Weapons`. Each row has:
- **`GripLocation` / `GripRotation`:** a small offset applied on top of the socket, for guns whose grip isn't at the same place as the preview gun's. Start at 0.
- **`LeftHandGrip`:** where the left hand should hold the gun, in gun-local space. It's only used if you use left-hand IK (next section).

**Quick tuning loop:**
1. In PIE, equip the gun, select it in the Outliner and move it live.
2. Copy the numbers.
3. Stop PIE, put them in the data table row, and save.

## 6. Optional: left-hand IK

Only if your posed left hand doesn't already reach the handguard. Two options:
- **Use our AnimBP:** set `bDriveArmsAnimation = true`. Note the known issue: the template's `CtrlRig_FPWarp` node in `ABP_WeaponArms` overrides the pose. Move it before the layered blend, or delete it.
- **Or add to your own AnimBP:**
  1. Add these variables: `bRifle` (bool), `LeftHandTarget` (vector, world space), `LeftHandAlpha` (float), `KickOffset` (vector), `KickRotation` (rotator).
  2. Add a **Two Bone IK** on `hand_l` (effector = `LeftHandTarget` in world space, joint target `lowerarm_l`), placed after any warp or control rig.
  3. The weapon system fills these variables every frame by name, but only when `bDriveArmsAnimation = true`. Otherwise, read them yourself from the component.

## 7. Recoil, sway, ADS and the scopes in hand mode

| Feature | In hand mode |
|---|---|
| **Camera recoil, spread, crosshair, ballistics** | Work the same; they don't depend on the hands. |
| **Gun kick and weapon sway** (walk bob, look sway, jump/land, breathing) | In camera mode they move the rig. In hand mode they are computed (`KickAmount`, `SwayLoc`, `SwayRot` on the component) but **not applied yet**. Apply them as an additive offset to the arms, e.g. `KickOffset`/`KickRotation` in the AnimBP or an additive bone offset on the clavicles. |
| **ADS** | Currently moves the camera rig so the sight lines up with screen centre. In hand mode the arms need an ADS pose instead: blend to a pose or apply a camera offset that puts the sight at screen centre, using `AimAlpha` (0..1) on the component as the blend weight. `GetSightPoint` on the gun gives the sight point in gun space. |
| **Scopes** | The picture-in-picture lens and scope camera are on the gun, so they work as long as ADS brings the scope's eyepiece in front of the camera (about 12 cm away). |

## 8. Test checklist (hand mode)

- [ ] Both characters spawn with the pistol in the right hand; no "Accessed None" in the log.
- [ ] 1/2/3 switch guns; all 7 sit correctly (table pickups); no clipping through the arms when looking down.
- [ ] Fire: the barrel points at the crosshair at 10 m and 50 m (bullets land on the crosshair).
- [ ] Reload: no error; shotgun reloads shell by shell.
- [ ] RMB: ADS lines the sight up with screen centre; 1.5x shows the red dot; 2-4x and 4-8x show the PiP lens.
- [ ] Recoil kicks the view and recovers; the gun kick is visible on the arms (if wired).
- [ ] Walk, turn, jump, crouch: the sway is visible on the arms (if wired).
- [ ] T/U/G/L attachments appear on the gun in the hand.
- [ ] Male and female both behave the same.
