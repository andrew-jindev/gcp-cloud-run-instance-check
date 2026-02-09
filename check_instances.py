import subprocess
import json
import sys
import os
from datetime import datetime, timedelta, timezone
import urllib.parse

def get_access_token():
    """GCP 액세스 토큰을 가져옵니다."""
    try:
        result = subprocess.run(["gcloud", "auth", "print-access-token"], capture_output=True, text=True, check=True)
        return result.stdout.strip()
    except Exception as e:
        print(f"Error getting access token: {e}")
        return None

def get_active_instance_count(project_id, service_name, region, token):
    """GCP Monitoring API를 사용하여 Cloud Run의 활성 인스턴스 수를 가져옵니다."""
    if not token:
        return 0
    
    # Cloud Run active instance count 필터
    filter_str = (
        f'metric.type="run.googleapis.com/container/instance_count" '
        f'AND resource.type="cloud_run_revision" '
        f'AND resource.labels.service_name="{service_name}" '
        f'AND resource.labels.location="{region}" '
        f'AND metric.labels.state="active"'
    )

    end_time = datetime.now(timezone.utc)
    start_time = end_time - timedelta(minutes=10)
    
    end_time_str = end_time.strftime("%Y-%m-%dT%H:%M:%SZ")
    start_time_str = start_time.strftime("%Y-%m-%dT%H:%M:%SZ")

    params = {
        "filter": filter_str,
        "interval.startTime": start_time_str,
        "interval.endTime": end_time_str,
    }
    query_string = urllib.parse.urlencode(params)
    url = f"https://monitoring.googleapis.com/v3/projects/{project_id}/timeSeries?{query_string}"

    cmd = [
        "curl", "-s", "-X", "GET",
        "-H", f"Authorization: Bearer {token}",
        url
    ]
    
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, check=True)
        if not result.stdout.strip():
            return 0
        data = json.loads(result.stdout)
        
        time_series = data.get("timeSeries", [])
        if not time_series:
            return 0
        
        total_active = 0
        for ts in time_series:
            points = ts.get("points", [])
            if points:
                # 첫 번째 포인트가 가장 최신
                val = points[0].get("value", {}).get("int64Value") or points[0].get("value", {}).get("doubleValue") or 0
                total_active += int(float(val))
        return total_active
    except Exception as e:
        print(f"Error fetching metrics for {service_name} ({project_id}): {e}")
        return 0

def main():
    # target.json 파일 경로
    target_file = "target.json"
    if not os.path.exists(target_file):
        print(f"Error: {target_file} not found.")
        sys.exit(1)

    with open(target_file, "r") as f:
        targets = json.load(f)

    token = get_access_token()
    if not token:
        print("Failed to get access token. Exiting.")
        sys.exit(1)

    results = []
    check_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    for entry in targets:
        project_id = entry.get("projectId")
        common_region = entry.get("region")
        cloud_runs = entry.get("cloudRuns", [])

        project_result = {
            "projectId": project_id,
            "checkTime": check_time,
            "results": []
        }

        print(f"Checking project: {project_id}...")

        for cr in cloud_runs:
            name = cr.get("name")
            expected = cr.get("expectedMinInstances", 0)
            region = cr.get("region") or common_region # 개별 리전 설정이 없으면 공통 리전 사용

            print(f"  - Service: {name}...", end=" ", flush=True)
            current_active = get_active_instance_count(project_id, name, region, token)
            
            if current_active == expected:
                status = "NORMAL"
                status_emoji = "✅"
            elif current_active < expected:
                status = "LOW"
                status_emoji = "⚠️"
            else: # current_active > expected
                status = "ALERT"
                status_emoji = "🚨"
            
            print(f"Active: {current_active} (Expected: {expected}) -> {status_emoji} {status}")

            project_result["results"].append({
                "name": name,
                "region": region,
                "currentActiveInstances": current_active,
                "expectedMinInstances": expected,
                "status": status,
                "statusEmoji": status_emoji
            })
        
        results.append(project_result)

    # 결과 저장
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_filename = f"check_result_{timestamp}.json"
    
    with open(output_filename, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)

    print(f"\nCheck completed. Results saved to: {output_filename}")

if __name__ == "__main__":
    main()
