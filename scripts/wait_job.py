"""GitHub 작업(keys-work) 하나가 끝날 때까지 한 번의 명령으로 기다린다(시험판).
  python3 scripts/wait_job.py <맡긴 시각 UTC ISO> [최대 초=420]
맡긴 시각 뒤에 시작된 keys-work 작업만 본다(사이트 배포 작업과 헷갈리지 않게). 15초마다 조용히 확인하고, 끝나면 한 줄만 출력한다."""
import json, subprocess, sys, time
since, limit = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 420
t0 = time.time()
while True:
    r = subprocess.run(['gh', 'run', 'list', '-R', 'hangseokemail-spec/seoks', '-w', 'keys-work.yml', '-L', '5',
                        '--json', 'status,conclusion,createdAt,displayTitle,databaseId'], capture_output=True, text=True)
    runs = [x for x in json.loads(r.stdout or '[]') if x['createdAt'] >= since]
    done = [x for x in runs if x['status'] == 'completed']
    if done:
        x = done[-1]; print(json.dumps({'끝남': True, '결과': x['conclusion'], '작업': x['displayTitle'][:40], '기다린_초': round(time.time() - t0)}, ensure_ascii=False)); break
    if time.time() - t0 > limit:
        print(json.dumps({'끝남': False, '상태': runs[0]['status'] if runs else '아직 시작 안 됨', '기다린_초': round(time.time() - t0)}, ensure_ascii=False)); break
    time.sleep(15)
