# Acadza Learning Recommender System

## Approach to the Build Task
I structured the solution around a robust FastAPI application serving as the backbone for the adaptive learning system.
1. **Data Ingestion & Cleaning**: Upon startup, the `/analyze` layer connects to the provided **Neon PostgreSQL** database utilizing SQLAlchemy and `asyncpg`. Given the varying structures in student marks (fractions, percentages, raw floats), a sophisticated `cleaner.py` was crafted. Utilizing Regex matching, I could normalize the `marks` dataset reliably into consistent `percentage`, `total_marks`, and `marks_obtained` columns to allow downstream numeric operations.
2. **Analysis Engine**: Using the data parsed from PostgreSQL, the `analyze_student()` function compiles a unified profile based on completion limits, time variables, skips, and accuracy patterns to surface exactly what chapters require practice or foundational instruction.
3. **Recommendation Engine**: The pipeline checks the highest-priority deficits surfaced by the Analytics engine, mapping each one to a target study task (`DOST`) like conceptually driven materials or high-speed precision drills. Qdrant is then hit with `SentenceTransformers` (`all-MiniLM-L6-v2`) via Cosine Similarity to find questions matching the specific weakness domain and difficulty criteria. Finally, I plugged these retrieved parameters into the **Groq Llama-3.3** model to generate an AI-tailored study-messaging step.

## Handling the Messy Marks & Assumptions
The `marks` field was incredibly noisy. I approached it using an extraction pipeline running through iterative regex conditions inside `normalize_marks`:
- `49/120 (40.8%)` vs `39/100`: We capture the fraction values and extract percentages. If no percentage was provided, we generate it directly from `score / baseline`.
- `+52 -8`: Evaluated the net logic without assuming a standard total score.
- `22` vs `72`: Converted straight to floats representing `marks_obtained` where possible.
  
I assumed that any `percentage` or `duration_minutes` that is natively missing or invalid could be inferred loosely based loosely on surrounding completion conditions, relying primarily on `avg_time_per_question_seconds` to derive student pacing metrics.

## Debug Process
**The Bug:** Located in `debug/recommender_buggy.py`, the core issue was an overwrite during vector normalization inside the `recommend()` function.
**Root Cause:** The calculation correctly obtained the student's unique relative delta profile via `student_profile = student_matrix[student_idx] - cohort_baseline`. However, it mistakenly computed `np.linalg.norm(cohort_baseline)` and reassigned `student_profile` to simply be the normalized version of the *average cohort vector*, eliminating any trace of individual weakness mapping. 
**The Fix:** I fixed the script by pointing the specific norm variable directly towards the generated `student_profile` vector (`profile_norm = np.linalg.norm(student_profile)`) and updating its normalization calculation downstream.
**Process:** The results showed identical recommendations regardless of the student inputted, pointing heavily towards a variable wipe or normalization bug in the latter half of the similarity array. I verified standard shapes but spotted the explicit reference issue within two variable steps visually.

## Future Enhancements
Given a production environment and more time, I would:
1. **Dynamic Cache Invalidation**: Currently using strict TTL bounds (1h-30m) via Redis. Introducing an event-driven cache wipe when new attempts pop into Postgres would heighten absolute responsiveness.
2. **Finer Embeddings**: `all-MiniLM-L6-v2` handles broad query retrieval decently; shifting to a domain-finetuned physics/math sentence transformer would provide hyper-accurate `DOST` mappings. 
3. **Concurrency Bounds for Qdrant/LLMs**: Explicit retry bounds with backoff metrics on the Neon & Qdrant setups to improve cold-start stability across cloud deployments, plus proper load balancing for maximum Groq limits.
