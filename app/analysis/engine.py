from collections import defaultdict

def analyze_student(attempts: list[dict]) -> dict:
    from app.ingestion.cleaner import normalize_marks
    # 1. Per-chapter stats
    chapter_stats = defaultdict(lambda: {
        "attempts": 0, "total_pct": 0, "skip_rates": [],
        "time_per_q": [], "completed": 0
    })
    
    for att in attempts:
        pct = normalize_marks(att.get("marks_raw")).get("percentage") if att.get("marks_raw") else att.get("percentage")
        if pct is None:
            pct = att.get("percentage") # from Neon
        skip_rate = att["skipped"] / att["total_questions"] if att.get("total_questions") else 0
        
        for chapter in att.get("chapters") or []:
            s = chapter_stats[chapter]
            s["attempts"] += 1
            if pct is not None:
                s["total_pct"] += pct
            s["skip_rates"].append(skip_rate)
            if att.get("avg_time_per_q_seconds"):
                s["time_per_q"].append(att["avg_time_per_q_seconds"])
            if att.get("completed"):
                s["completed"] += 1

    # 2. Derived per-chapter metrics
    chapter_profiles = {}
    for ch, s in chapter_stats.items():
        n = s["attempts"]
        time_vals = s["time_per_q"]
        chapter_profiles[ch] = {
            "avg_accuracy": round(s["total_pct"] / n, 1) if n else 0,
            "avg_skip_rate": round(sum(s["skip_rates"]) / n, 2) if n else 0,
            "avg_time_per_q": round(sum(time_vals) / len(time_vals), 1) if time_vals else 0,
            "completion_rate": round(s["completed"] / n, 2) if n else 0,
            "attempts": n
        }

    # 3. Classify chapters
    weak_chapters = [ch for ch, p in chapter_profiles.items() 
                     if p["avg_accuracy"] < 45 or p["avg_skip_rate"] > 0.25]
    strong_chapters = [ch for ch, p in chapter_profiles.items() 
                       if p["avg_accuracy"] >= 65]

    # 4. Overall stats
    all_pcts = [a["percentage"] for a in attempts if a.get("percentage") is not None]
    if not all_pcts:
        # Fallback to normalized raw marks if 'percentage' wasn't set fully
        all_pcts = [normalize_marks(a.get("marks_raw"))["percentage"] for a in attempts if normalize_marks(a.get("marks_raw"))["percentage"] is not None]
    
    overall_accuracy = sum(all_pcts) / len(all_pcts) if all_pcts else 0
    abort_rate = sum(1 for a in attempts if not a.get("completed")) / len(attempts) if attempts else 0
    
    time_eff = [a["avg_time_per_q_seconds"] for a in attempts if a.get("avg_time_per_q_seconds")]
    avg_speed = sum(time_eff) / len(time_eff) if time_eff else 0

    # 5. Speed classification
    speed_label = "slow" if avg_speed > 150 else "medium" if avg_speed > 100 else "fast"
    
    # 6. Trend: compare last 2 attempts vs first 2
    trend = "stable"
    if len(all_pcts) >= 4:
        trend = "improving" if sum(all_pcts[-2:]) > sum(all_pcts[:2]) else "declining"
        
    return {
        "overall_accuracy": round(overall_accuracy, 1),
        "abort_rate": round(abort_rate, 2),
        "avg_speed": round(avg_speed, 1),
        "speed_label": speed_label,
        "trend": trend,
        "weak_chapters": sorted(weak_chapters, key=lambda c: chapter_profiles[c]["avg_accuracy"]),
        "strong_chapters": strong_chapters,
        "chapter_profiles": chapter_profiles,
        "total_attempts": len(attempts),
        "subjects_attempted": list(set(a.get("subject") for a in attempts if a.get("subject")))
    }
