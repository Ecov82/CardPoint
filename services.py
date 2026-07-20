from datetime import datetime

def calculate_hours(start_dt: datetime, end_dt: datetime) -> float:
    """Calcula a duração em horas entre dois datetimes."""
    return (end_dt - start_dt).total_seconds() / 3600