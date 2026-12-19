def seed_questions(model):
    signs = [
        ("What does a red octagonal sign mean?", ["Stop", "Give way", "No parking"], 0),
        ("What does an inverted triangle with a red border mean?", ["Stop", "Give way", "One way"], 1),
        ("A red circle with 40 inside sets which limit?", ["Minimum speed", "Weight", "Maximum speed in km/h"], 2),
        ("A red disc with a horizontal white bar means?", ["No entry", "Hospital", "No parking"], 0),
        ("A triangular sign showing children warns of what?", ["Play area only", "School ahead", "No pedestrians"], 1),
        ("A horn crossed out in a red circle means?", ["Sound horn", "Horns prohibited", "Sharp bend"], 1),
    ]
    rules = [
        ("Which side of the road do you drive on in India?", ["Right", "Centre", "Left"], 2),
        ("What should you do at a steady red light to go straight?", ["Stop before the line", "Speed up", "Follow the car ahead"], 0),
        ("Before changing lanes, what should you do?", ["Only signal", "Check mirrors, signal and check blind spots", "Only sound the horn"], 1),
        ("Who must wear a helmet on a scooter?", ["Only the rider", "Only the passenger", "Rider and passenger"], 2),
        ("A pedestrian is using a zebra crossing. What should you do?", ["Stop and let them cross", "Honk", "Overtake"], 0),
        ("An ambulance approaches with its siren on. What should you do?", ["Race ahead", "Block the lane", "Give way safely"], 2),
    ]
    model.objects.bulk_create([
        model(topic=topic, text=text, options=options, answer=answer)
        for topic, rows in [("road_signs", signs), ("traffic_rules", rules)]
        for text, options, answer in rows
    ])
