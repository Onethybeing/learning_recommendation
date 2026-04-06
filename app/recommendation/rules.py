def get_dost_steps(analysis: dict) -> list[dict]:
    steps = []
    
    total_attempts = analysis.get("total_attempts", 0)
    weak_chapters = analysis.get("weak_chapters", [])
    chapter_profiles = analysis.get("chapter_profiles", {})
    avg_speed = analysis.get("avg_speed", 0)
    abort_rate = analysis.get("abort_rate", 0)
    overall_acc = analysis.get("overall_accuracy", 0)
    
    # Step 1: Handle first encounters or very few sessions
    if total_attempts <= 2:
        for ch in weak_chapters[:2]:
            steps.append({
                "dost_type": "concept",
                "target_chapter": ch,
                "reasoning": "Building foundation for initial sessions"
            })
        return steps

    # Step 1: Weakest chapter
    if weak_chapters:
        weakest = weak_chapters[0]
        prof = chapter_profiles.get(weakest, {})
        acc = prof.get("avg_accuracy", 0)
        skip = prof.get("avg_skip_rate", 0)
        
        if acc < 40:
            dost = "concept"
            reason = f"Avg accuracy {acc}% on {weakest} — deep conceptual gap"
        elif acc < 60:
            dost = "practiceAssignment"
            reason = f"Avg accuracy {acc}% on {weakest} — needs drilling"
        elif skip > 0.25:
            dost = "pickingPower"
            reason = f"Skip rate {skip*100}% on {weakest} — avoids hard ones"
        else:
            dost = "formula"
            reason = "General review needed"
            
        steps.append({
            "dost_type": dost,
            "target_chapter": weakest,
            "reasoning": reason
        })

    # Step 2: Speed or Abort rate or second weakest
    if abort_rate > 0.4:
        steps.append({
            "dost_type": "revision",
            "target_chapter": "General",
            "reasoning": f"High abort rate ({abort_rate*100}%) — burnout pattern"
        })
    elif avg_speed > 150:
        steps.append({
            "dost_type": "speedRace",
            "target_chapter": weak_chapters[1] if len(weak_chapters) > 1 else (weak_chapters[0] if weak_chapters else "General"),
            "reasoning": f"Speed {avg_speed}s/q — needs pacing drills"
        })
    else:
        if len(weak_chapters) > 1:
            ch2 = weak_chapters[1]
            steps.append({
                "dost_type": "practiceAssignment",
                "target_chapter": ch2,
                "reasoning": f"Targeting second weakest chapter: {ch2}"
            })

    # Step 3: Consolidation
    if overall_acc > 60 and analysis.get("avg_skip_rate", 0) < 0.2:
        steps.append({
            "dost_type": "practiceTest",
            "target_chapter": "Full Syllabus",
            "reasoning": f"Overall accuracy {overall_acc}% — ready for full mock"
        })
    else:
        steps.append({
            "dost_type": "practiceAssignment",
            "target_chapter": weak_chapters[2] if len(weak_chapters) > 2 else (weak_chapters[0] if weak_chapters else "General"),
            "reasoning": "Consolidation with medium difficulty practice"
        })

    # Fill in step numbers and subjects
    for i, s in enumerate(steps):
        s["step"] = i + 1
        s["target_subject"] = "Physics" # Default for now
        s["params"] = {}
        
    return steps
