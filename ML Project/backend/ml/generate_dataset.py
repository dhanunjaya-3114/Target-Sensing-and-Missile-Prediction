"""Create a deterministic, wholly fictional teaching dataset."""
import csv
import random

from backend.config import DATA_DIR, DATASET_PATH

SEED = 271828
TERRAINS = ("Plain", "Plateau", "Mountain", "Coastal", "Desert")
ATMOSPHERES = ("Normal", "Humid", "Dry", "Unstable", "Unknown")
FIELDS = ("temperature", "humidity", "wind_speed", "elevation", "terrain", "atmosphere", "fictional_class")


def generate_dataset(rows=1200, seed=SEED):
    rng = random.Random(seed)
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    with DATASET_PATH.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=FIELDS)
        writer.writeheader()
        for _ in range(rows):
            temperature = round(rng.uniform(-5, 43), 1)
            humidity = rng.randint(15, 96)
            wind = round(rng.uniform(0, 42), 1)
            elevation = rng.randint(0, 3100)
            terrain = rng.choice(TERRAINS)
            atmosphere = rng.choice(ATMOSPHERES)
            # Artificial rules create learnable targets for a classroom exercise.
            score = (humidity - 55) / 18 + (terrain in ("Coastal", "Mountain")) * .8 + (atmosphere == "Humid") * .6
            score -= (temperature - 20) / 35 + (terrain == "Desert") * .7 + (atmosphere == "Dry") * .5
            score += (wind - 20) / 40 + (atmosphere == "Unstable") * .3
            # Synthetic educational labels only; these do not model real missile capability.
            label = "Ballistic Missile" if score > .75 else "Long-Range Missile" if score < -.75 else "Air Missile"
            writer.writerow({"temperature": temperature, "humidity": humidity, "wind_speed": wind,
                             "elevation": elevation, "terrain": terrain, "atmosphere": atmosphere,
                             "fictional_class": label})
    return DATASET_PATH


if __name__ == "__main__":
    print(f"Generated deterministic synthetic dataset: {generate_dataset()}")
