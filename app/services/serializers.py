from .. import models as m


def training_out(t: m.Training) -> dict:
    return {
        "id": t.id, "training_type": t.training_type.name,
        "training_date": t.training_date.isoformat(), "notes": t.notes,
        "running": None if not t.running else {
            "distance_km": float(t.running.distance_km), "pace": t.running.pace,
            "average_heart_rate": t.running.average_heart_rate,
            "run_description": t.running.run_description},
        "exercises": [{
            "id": te.id, "exercise_id": te.exercise_id, "uses_weight": te.exercise.uses_weight, "name": te.exercise.name, "order_no": te.order_no,
            "sets": [{"set_number": s.set_number, "repetitions": s.repetitions,
                      "weight_kg": None if s.weight_kg is None else float(s.weight_kg)} for s in te.sets]} for te in t.exercises],
    }
