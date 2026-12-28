실제 드론에서 사용될 드론 통신 컨테이너를 만들겁니다.

우분투 버전은 22.04

들어가는 프로그램은 mavlink_router, uXRCE-DDS Agent v2.4.3

컨테이너는 실행되는 즉시 두 프로그램이 실행되어야 합니다.

또한 각각 사용하는 USB to UART 보드의 별칭은 다음과 같습니다.

mavlink_router ----->  /dev/pixhawk_mavlink
uXRCE-DDS Agent ----------> /dev/pixhawk_dds

기존에 mavlink_router 실행에 사용되던 스크립트는 다음과 같습니다.


start_mavlink_router.sh
```bash
#!/usr/bin/env bash
set -Eeuo pipefail

# QGC 연결과 RTK 보정 데이터 전달에 사용하는 기존 지상국 목록입니다.
MAVLINK_GROUND_STATION_IPS=(
    # "100.91.190.20"   # 희찬 노트북
    "100.73.40.80"    # 연구실 PC
    "100.71.165.38"   # 희찬 태블릿
)

MAVLINK_PORT="${MAVLINK_PORT:-14550}"
MAVLINK_DEVICE="${MAVLINK_DEVICE:-/dev/pixhawk_mavlink}"
MAVLINK_BAUD="${MAVLINK_BAUD:-921600}"

die() {
    echo "Error: $*" >&2
    exit 1
}

command -v mavlink-routerd >/dev/null 2>&1 || die "mavlink-routerd was not found"
[[ -c "$MAVLINK_DEVICE" ]] || die "Serial device was not found: ${MAVLINK_DEVICE}"
[[ -r "$MAVLINK_DEVICE" && -w "$MAVLINK_DEVICE" ]] || die \
    "Serial device is not readable/writable: ${MAVLINK_DEVICE}"
[[ "$MAVLINK_PORT" =~ ^[0-9]{1,5}$ ]] || die "MAVLINK_PORT must be an integer from 1 to 65535"
((10#$MAVLINK_PORT >= 1 && 10#$MAVLINK_PORT <= 65535)) || die \
    "MAVLINK_PORT must be an integer from 1 to 65535"
[[ "$MAVLINK_BAUD" =~ ^[1-9][0-9]*$ ]] || die "MAVLINK_BAUD must be a positive integer"
((${#MAVLINK_GROUND_STATION_IPS[@]} > 0)) || die "No MAVLink ground station IP is configured"

router_command=(mavlink-routerd)
echo "Starting MAVLink Router for QGroundControl and RTK corrections."
echo "Serial link: ${MAVLINK_DEVICE}:${MAVLINK_BAUD}"
echo "Ground stations:"
for ip in "${MAVLINK_GROUND_STATION_IPS[@]}"; do
    echo "  - ${ip}:${MAVLINK_PORT}"
    router_command+=(-e "${ip}:${MAVLINK_PORT}")
done
router_command+=("${MAVLINK_DEVICE}:${MAVLINK_BAUD}")

echo "Press Ctrl+C to stop MAVLink Router."
# 단일 프로세스를 foreground로 실행해 종료 신호와 종료 코드를 그대로 전달합니다.
exec "${router_command[@]}"


```

확정된 작업 범위
- 목표 — Ubuntu 22.04 기반 컨테이너 하나에서 시작과 동시에 MAVLink Router와 uXRCE-DDS Agent v2.4.3을 자동으로 실행합니다.
- 사용자 — QGroundControl로 실제 드론을 운용하고 RTK 보정 데이터를 보내는 지상국 사용자입니다.
- 운용 목적 — 드론 부팅 시 USB 장치 인식 순서와 관계없이 준비된 통신부터 사용합니다.
- 성공 기준 — 각 프로그램은 담당 장치가 인식될 때까지 독립적으로 재시도하고, 장치가 준비되면 즉시 실행됩니다. 운용 중 한쪽 연결이 끊겨도 다른 쪽 통신은 계속되며, 장치가 다시 인식되면 연결이 자동으로 복구됩니다.
- 통신 설정 — MAVLink는 /dev/pixhawk_mavlink, DDS는 /dev/pixhawk_dds를 사용합니다. 두 UART 모두 921600 bps입니다. 기존 지상국 100.73.40.80과 100.71.165.38에 기본 UDP 포트 14550으로 연결합니다.
- 범위 제외 — 호스트의 USB 장치 별칭 설정과 Pixhawk 펌웨어 설정 변경은 제외합니다.