#!/usr/bin/env python3
"""Scrape US junior short track speedskaters from shorttracklive.info"""
import re, json, time, urllib.request

BASE = "https://www.shorttracklive.info/"

def log(msg): print(msg, flush=True)

def fetch(url):
    try:
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
        with urllib.request.urlopen(req, timeout=15) as resp:
            return resp.read().decode('utf-8', errors='replace')
    except Exception as e:
        return ""

def time_to_seconds(t):
    try:
        if ':' in t:
            p = t.split(':')
            return float(p[0]) * 60 + float(p[1])
        return float(t)
    except:
        return 99999

def extract_skater_ids(html):
    matches = re.findall(r"skaterid=(\d+)[^'\"]*['\"]>([^<]+)</a>", html)
    skaters = {}
    for sid, name in matches:
        name = name.replace('&nbsp;', ' ').replace('\t', '').strip()
        if name and len(name) > 3:
            skaters[sid] = name
    return skaters

def parse_skater_page(html):
    info = {}
    
    # Name
    m = re.search(r"Name:</td>\s*<td[^>]*>([^<]+)", html)
    if m: info['name'] = m.group(1).replace('&nbsp;', ' ').strip()
    
    # Country
    m = re.search(r"Country:</td>\s*<td[^>]*>([^<&]+)", html)
    if m: info['country'] = m.group(1).strip()
    
    # Gender
    m = re.search(r"Gender:</td>\s*<td[^>]*>([^<]+)", html)
    if m: info['gender'] = 'F' if 'oman' in m.group(1) else 'M'
    
    # Age
    m = re.search(r"Age:</td><td[^>]*>(\d+)", html)
    if m: info['age'] = int(m.group(1))
    
    # Age-Category
    m = re.search(r"Age-Category:</td><td[^>]*>([^<&]+)", html)
    if m: info['age_category'] = m.group(1).strip()
    
    # Club
    m = re.search(r"Club:</td><td[^>]*>([^<]+)", html)
    if m: info['club'] = m.group(1).strip()
    
    # PBs from the Best table
    pbs = {}
    pb_start = html.find("id='Best'")
    if pb_start > 0:
        pb_section = html[pb_start:pb_start+10000]
        # Each row: <td>500 m</td><td>WOMEN</td><td style='font-weight:bold;'>44.715</td>
        rows = re.findall(r"<td>(\d+)\s*m</td><td>[^<]*</td><td[^>]*>([\d:\.]+)</td>", pb_section)
        for dist, t in rows:
            key = f"{dist}m"
            if key not in pbs or time_to_seconds(t) < time_to_seconds(pbs[key]):
                pbs[key] = t
    
    info['pbs'] = pbs
    return info

def main():
    comps = [
        (1019, 20, "2026 US ST Champs"),
        (1029, 20, "2026 Jr Nationals"),
        (1008, 20, "2025 Age Class Nats"),
    ]
    
    all_ids = {}
    for comp_id, saison, name in comps:
        log(f"Scanning {name}...")
        html = fetch(f"{BASE}index.php?comp={comp_id}&m=0&saison={saison}")
        if html:
            ids = extract_skater_ids(html)
            log(f"  Found {len(ids)} skaters")
            all_ids.update(ids)
        time.sleep(0.3)
    
    log(f"Total unique IDs: {len(all_ids)}")
    
    skaters = []
    for i, (sid, name) in enumerate(all_ids.items()):
        if (i+1) % 20 == 0:
            log(f"  [{i+1}/{len(all_ids)}]")
        
        html = fetch(f"{BASE}index.php?comp=1029&skaterid={sid}&m=12&saison=20")
        if not html:
            time.sleep(0.2)
            continue
        
        info = parse_skater_page(html)
        if not info.get('name'):
            info['name'] = name
        
        if info.get('country', '') != 'USA':
            time.sleep(0.1)
            continue
        
        cat = info.get('age_category', '').lower()
        age = info.get('age', 99)
        is_junior = 'junior' in cat or age <= 19
        
        if not is_junior:
            time.sleep(0.1)
            continue
        
        info['skater_id'] = sid
        skaters.append(info)
        log(f"    + {info['name']} ({info.get('age_category','?')}, {info.get('gender','?')}, PBs: {len(info['pbs'])})")
        time.sleep(0.15)
    
    log(f"\nFound {len(skaters)} US junior skaters")
    
    out = '/Users/garychen/.openclaw/workspace-oliviaagent/shorttrack-data.json'
    with open(out, 'w') as f:
        json.dump(skaters, f, indent=2)
    log(f"Saved {out}")

if __name__ == '__main__':
    main()
