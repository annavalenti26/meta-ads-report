from sqlalchemy.orm import Session

DEFAULT_KEYWORDS: list[tuple[str, str | None]] = [
    ("hotel", "matches Hotel, Hotels, Hotelgroep"),
    ("hostel", None),
    ("resort", None),
    ("motel", None),
    ("b&b", "Bed & Breakfast shorthand"),
    ("bed and breakfast", None),
    ("bed & breakfast", None),
    ("camping", "Dutch + English for campsite"),
    ("kampeerterrein", None),
    ("vakantiepark", None),
    ("vakantiehuis", None),
    ("bungalowpark", None),
    ("recreatiepark", None),
    ("recreatiecentrum", None),
    ("horeca", "Dutch umbrella term for hospitality"),
    ("restaurant", None),
    ("brasserie", None),
    ("bistro", None),
    ("herberg", "Dutch for inn / hostelry"),
    ("herbergier", None),
    ("guesthouse", None),
    ("gasthof", None),
    ("gasthaus", None),
    ("conferentiehotel", None),
    ("strandhotel", None),
    ("strandpaviljoen", None),
]


def seed(session: Session) -> None:
    """Insert any default keywords missing from the DB. Idempotent."""
    from .models import HospitalityKeyword

    existing = {k.pattern for k in session.query(HospitalityKeyword).all()}
    added = 0
    for pattern, notes in DEFAULT_KEYWORDS:
        if pattern in existing:
            continue
        session.add(HospitalityKeyword(pattern=pattern, notes=notes, active=True))
        added += 1
    if added:
        session.commit()
