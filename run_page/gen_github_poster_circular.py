import json
import os
import subprocess
from collections import defaultdict

RUNNING_ACTIVITY_TYPES = {"Run", "VirtualRun"}


def build_daily_running_distances(activities):
    daily_distance = defaultdict(float)
    for activity in activities:
        if activity.get("type") not in RUNNING_ACTIVITY_TYPES:
            continue
        start_date_local = activity.get("start_date_local")
        distance = activity.get("distance")
        if not start_date_local or distance is None:
            continue
        date_str = str(start_date_local).split(" ")[0]
        distance_km = float(distance) / 1000.0
        daily_distance[date_str] += distance_km
    return {date: round(dist, 2) for date, dist in sorted(daily_distance.items())}


def compute_year_range(daily_distances):
    years = [
        int(date_str[:4])
        for date_str in daily_distances
        if len(date_str) >= 4 and date_str[:4].isdigit()
    ]
    if not years:
        raise ValueError("No running activities found to generate circular SVG.")
    return f"{min(years)}-{max(years)}"


def generate_circular_svg(base_dir=None, athlete=None, runner=subprocess.run):
    if base_dir is None:
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    activities_file = os.path.join(base_dir, "src", "static", "activities.json")
    final_svg_dir = os.path.join(base_dir, "OUT_FOLDER")
    json_out_file = os.path.join(final_svg_dir, "github_poster_data.json")
    svg_file = os.path.join(final_svg_dir, "json_circular.svg")

    if not os.path.exists(activities_file):
        raise FileNotFoundError(f"activities.json not found: {activities_file}")

    with open(activities_file, "r", encoding="utf-8") as f:
        activities = json.load(f)

    out_data = build_daily_running_distances(activities)
    year_range = compute_year_range(out_data)

    os.makedirs(final_svg_dir, exist_ok=True)
    if os.path.exists(svg_file):
        os.remove(svg_file)

    with open(json_out_file, "w", encoding="utf-8") as f:
        json.dump(out_data, f, indent=2)

    print(f"Running github_poster for years {year_range}...")
    cmd = [
        "github_poster",
        "json",
        "--json_file",
        json_out_file,
        "--me",
        athlete or os.environ.get("ATHLETE", "Jinlei"),
        "--is-circular",
        "--year",
        year_range,
    ]
    runner(cmd, cwd=base_dir, check=True)

    if not os.path.exists(svg_file):
        raise FileNotFoundError(f"Error: {svg_file} not generated.")

    with open(svg_file, "r", encoding="utf-8") as f:
        content = f.read()
    content = content.replace(" times", " km")
    with open(svg_file, "w", encoding="utf-8") as f:
        f.write(content)
    print(f"Replaced 'times' with 'km' in {svg_file}")
    return svg_file


def main():
    generate_circular_svg()


if __name__ == "__main__":
    main()
