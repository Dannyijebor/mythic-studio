from pathlib import Path

def compute_spatial_map(story, world, storyboard, staging, assembly, seed):
    """Engine 31: full environment & staging map before camera shoots."""
    env_type = (world.get("locations") or [{}])[0].get("type", "city")
    is_city = env_type in ("city", "village", "citadel", "castle", "bridge")
    # Safe acting stage radius: actors stand inside 4.5m radius
    spatial = {
        "ground_z": 0.0,
        "stage_radius": 4.8,
        "clear_lane_half_width": 2.4 if is_city else 3.5,
        "env_type": env_type,
        "is_city": is_city,
        "sky": assembly.get("sky"),
        "assembly_models": assembly.get("models", []),
        "actors": {
            "protagonist": {"loc": [-1.05, 0.0, 0.0], "rot": 1.05, "height": 1.78,
                            "face_target": "antagonist"},
            "antagonist": {"loc": [1.05, 0.0, 0.0], "rot": -1.05, "height": 1.84,
                           "face_target": "protagonist"},
        },
        # Precomputed camera stations in world meters (engine 33 uses these + raycast)
        "camera_stations": {
            "establishing": {"pos_start": [-6.5, -14.0, 6.8], "pos_end": [-3.0, -10.5, 5.2],
                             "target": [0.0, 2.5, 1.6], "lens": 24},
            "follow_back":  {"pos_start": [-0.4, -3.6, 1.62], "pos_end": [0.2, -3.1, 1.58],
                             "target": [0.2, 4.0, 1.35], "lens": 35},
            "wide_two":     {"pos_start": [-0.35, -6.2, 1.95], "pos_end": [0.35, -5.7, 1.9],
                             "target": [0.0, 0.2, 1.15], "lens": 28},
            "proto":        {"pos_start": [-2.35, -1.65, 1.62], "pos_end": [-2.10, -1.50, 1.58],
                             "target": [-1.05, 0.0, 1.52], "lens": 65},
            "anta":         {"pos_start": [2.35, -1.65, 1.68], "pos_end": [2.10, -1.50, 1.62],
                             "target": [1.05, 0.0, 1.56], "lens": 65},
            "ots_proto":    {"pos_start": [-1.95, -1.15, 1.60], "pos_end": [-1.82, -1.02, 1.58],
                             "target": [1.05, 0.0, 1.45], "lens": 50},
            "ots_anta":     {"pos_start": [1.95, -1.15, 1.65], "pos_end": [1.82, -1.02, 1.62],
                             "target": [-1.05, 0.0, 1.45], "lens": 50},
            "hero_low":     {"pos_start": [-1.8, -3.2, 0.85], "pos_end": [-1.3, -2.8, 0.95],
                             "target": [-1.05, 0.0, 1.25], "lens": 35},
            "action":       {"pos_start": [-3.0, -4.6, 1.45], "pos_end": [2.6, -4.3, 1.38],
                             "target": [0.0, 0.0, 1.15], "lens": 28},
        },
        # Building / street / car / lamp slots (outside acting zone, grounded)
        "slots": {
            "left_buildings":  [[-8.5, 3.0], [-9.5, 9.0], [-8.0, 15.0], [-11.0, -3.0]],
            "right_buildings": [[8.5, 3.0], [9.5, 9.0], [8.0, 15.0], [11.0, -3.0]],
            "back_buildings":  [[-4.0, 19.0], [4.0, 20.0], [0.0, 23.0]],
            "street_lamps":    [[-3.4, 2.2], [3.4, 2.2], [-3.4, 8.5], [3.4, 8.5], [-3.4, 15.0], [3.4, 15.0]],
            "cars":            [[-4.6, 5.2, 0.0], [4.8, 10.5, 3.14], [-4.8, 13.0, 0.0]],
            "npc_people":      [[-3.8, 6.0], [4.1, 7.5], [-4.2, 11.0]],
            "background_ring": [[-16, 14], [16, 14], [-18, 2], [18, 2], [-10, 24], [10, 24], [0, 28]],
        },
        "lighting": {
            "sun_azimuth_deg": 28,
            "sun_elevation_deg": 42,
            "sun_energy": 3.2,
            "rim_color": [0.45, 0.72, 1.0],
            "fill_color": [0.95, 0.9, 0.85],
            "fog_density": 0.0012,
        },
    }
    return spatial

def compute_interactions(story, world, screenplay, staging, spatial, seed):
    """Engine 34: per-scene environment & actor interactions."""
    interactions = []
    for sc in screenplay.get("scenes", []):
        n = sc["number"]
        if n == 1:
            ev = ["protagonist_faces_antagonist", "lantern_pulse_on_narrator",
                  "car_headlights_on_street", "npc_walk_bg"]
        elif n == 2:
            ev = ["protagonist_steps_forward", "antagonist_gestures_cast",
                  "street_lamp_glow_near", "dust_particles_at_feet"]
        else:
            ev = ["combat_clash_vfx_ring", "ground_impact_ring", "car_alarm_light_pulse",
                  "camera_orbit_action", "both_actors_face_each_other"]
        interactions.append({
            "scene": n,
            "events": ev,
            "actor_focus": {"protagonist": "antagonist", "antagonist": "protagonist"},
            "ambient": "city_night_lights" if spatial.get("is_city") else "nature_ambient",
        })
    return {"scenes": interactions}
