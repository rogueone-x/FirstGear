"""Initial curriculum, shared by the initial migration and demo reset."""

CURRICULUM = {
    "car": (
        "Steering",
        "Clutch and gears",
        "Braking",
        "Mirrors and signals",
        "Lane discipline",
        "Hill start",
        "Reverse parking",
        "Parallel parking",
        "Traffic junctions",
    ),
    "scooter": (
        "Balance",
        "Throttle control",
        "Braking",
        "Turning",
        "Signals and mirrors",
        "Figure of eight",
        "Traffic junctions",
    ),
}


def initial_skills(model):
    return [
        model(vehicle_type=vehicle_type, name=name, position=position)
        for vehicle_type, names in CURRICULUM.items()
        for position, name in enumerate(names, start=1)
    ]
