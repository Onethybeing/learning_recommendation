import re

def normalize_marks(raw) -> dict:
    if isinstance(raw, (int, float)):
        return {"marks_obtained": float(raw), "total_marks": None, "percentage": None}
    
    s = str(raw).strip()
    
    m = re.match(r'^([\d.]+)\s*/\s*([\d.]+)(?:\s*\(([\d.]+)%\))?', s)
    if m:
        obtained = float(m.group(1))
        total = float(m.group(2))
        pct = float(m.group(3)) if m.group(3) else round(obtained / total * 100, 2)
        return {"marks_obtained": obtained, "total_marks": total, "percentage": pct}
        
    m = re.match(r'^\+(\d+)\s*-(\d+)$', s)
    if m:
        net = int(m.group(1)) - int(m.group(2))
        return {"marks_obtained": float(net), "total_marks": None, "percentage": None}
        
    m = re.match(r'^[\d.]+$', s)
    if m:
        return {"marks_obtained": float(s), "total_marks": None, "percentage": None}
        
    return {"marks_obtained": 0.0, "total_marks": None, "percentage": None}

def normalize_id(raw_id) -> str:
    if isinstance(raw_id, dict) and "$oid" in raw_id:
        return raw_id["$oid"]
    return str(raw_id)
