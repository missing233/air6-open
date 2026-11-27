#!/bin/sh
# ==============================================================================
# SoftBank Air6 — AirOS 满血开源免费版 (2CC~4CC CA) 路由器端原子刷写程序
# 作者 ID: macyoe | 永久免费公开版本，严禁任何形式倒卖改名收费！
# ==============================================================================
set -eu

ASSUME_YES=0
NO_REBOOT=0
SKIP_BACKUP=0

for arg in "$@"; do
    case "$arg" in
        --yes|-y) ASSUME_YES=1 ;;
        --no-reboot) NO_REBOOT=1 ;;
        --skip-backup) SKIP_BACKUP=1 ;;
        *) echo "Unknown arg: $arg" >&2; exit 1 ;;
    esac
done

SCRIPT_DIR="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
PKG_DIR="$(CDPATH= cd -- "$SCRIPT_DIR/.." && pwd)"

echo "============================================================"
echo " SoftBank Air6 — 原版 OpenWrt 23.05.5 (20261109) 满血解锁版 (2CC~4CC CA)"
echo " 作者 ID: macyoe  |  官方交流 QQ 群: 1137666723"
echo " 无任何加密锁 · SSH(:22)/Web终端(:7681)/LuCI/ADB 全端口开放"
echo "============================================================"

if [ "$(id -u)" != "0" ]; then
    echo "[FATAL] 必须使用 root 用户执行刷机脚本！" >&2
    exit 1
fi

if ! grep -qx "PARTNAME=qraw" /sys/class/block/mmcblk0p42/uevent 2>/dev/null || \
   ! grep -qx "PARTNAME=user_data" /sys/class/block/mmcblk0p43/uevent 2>/dev/null; then
    echo "[FATAL] 分区表不匹配：请确认目标机型为 SoftBank Air Terminal 6 (MT6990)！" >&2
    exit 1
fi

if [ ! -f "$PKG_DIR/checksums.sha256" ]; then
    echo "[FATAL] 缺少 $PKG_DIR/checksums.sha256 校验清单！" >&2
    exit 1
fi

echo "-> 正在校验刷机包全部文件 SHA-256 完整性 ..."
(
    cd "$PKG_DIR"
    if ! sha256sum -c checksums.sha256 >/dev/null 2>&1; then
        while read -r exp_h rel_f; do
            [ -n "${exp_h:-}" ] || continue
            rel_f="${rel_f#\*}"
            got_h="$(sha256sum "$rel_f" | awk '{print $1}')"
            if [ "$got_h" != "$exp_h" ]; then
                echo "[FATAL] 文件校验失败: $rel_f (期望 $exp_h 实际 $got_h)" >&2
                exit 1
            fi
        done < checksums.sha256
    fi
)
echo "[OK] 刷机包全量 SHA-256 校验 100% 通过！"

if [ "$ASSUME_YES" != "1" ]; then
    printf "\n即将刷入 原版 OpenWrt 23.05.5 满血版 (作者 ID: macyoe，保留本机 IMEI/校准/MAC)。输入 YES 继续: "
    read -r ans
    [ "$ans" = "YES" ] || { echo "已取消。"; exit 0; }
fi

stream_gz() {
    base="$1"
    if [ -f "$base" ]; then
        gzip -dc "$base"
    elif [ -f "${base}.part.00" ]; then
        cat "${base}".part.* | gzip -dc
    else
        echo "[FATAL] 找不到镜像文件: $base" >&2
        return 1
    fi
}

BACKUP_DIR="/tmp/air6_factory_backup"
if [ "$SKIP_BACKUP" != "1" ]; then
    echo ""
    echo "=== [阶段 1/5] 备份本机唯一 IMEI / 校准 / MAC 分区 ==="
    rm -rf "$BACKUP_DIR"
    sh "$SCRIPT_DIR/backup_device.sh" "$BACKUP_DIR"
else
    echo ""
    echo "=== [阶段 1/5] 电脑端已完成本机唯一校准分区备份 ==="
fi

echo ""
echo "=== [阶段 2/5] 安全注入 NL06_001 射频继承表与 NLCA_001 满血多载波表 ==="
TEMP_NV_MNT=""
NV_ROOT="/mnt/vendor/nvdata"
NVDATA_DEV="/dev/mmcblk0p4"
for uev in /sys/class/block/mmcblk0p*/uevent; do
    if [ -f "$uev" ] && grep -qx "PARTNAME=nvdata" "$uev" 2>/dev/null; then
        NVDATA_DEV="/dev/$(basename "$(dirname "$uev")")"
        break
    fi
done
EXISTING_NV_MNT="$(awk -v d="$NVDATA_DEV" '$1 == d {print $2; exit}' /proc/mounts 2>/dev/null || true)"
if [ -n "$EXISTING_NV_MNT" ]; then
    NV_ROOT="$EXISTING_NV_MNT"
elif ! mount | grep -q " on /mnt/vendor/nvdata "; then
    TEMP_NV_MNT="/tmp/_mnt_nvdata_$$"
    mkdir -p "$TEMP_NV_MNT"
    if mount -t ext4 "$NVDATA_DEV" "$TEMP_NV_MNT" 2>/dev/null; then
        NV_ROOT="$TEMP_NV_MNT"
    fi
fi

if [ -d "$NV_ROOT/md/NVRAM/CALIBRAT" ]; then
    cp -f "$PKG_DIR/nvdata_patch/NL06_001_patched" "$NV_ROOT/md/NVRAM/CALIBRAT/NL06_001"
    chmod 644 "$NV_ROOT/md/NVRAM/CALIBRAT/NL06_001"
fi
if [ -d "$NV_ROOT/md/NVRAM/NVD_DATA" ]; then
    cp -f "$PKG_DIR/nvdata_patch/NLCA_001_2cc" "$NV_ROOT/md/NVRAM/NVD_DATA/NLCA_001"
    chmod 644 "$NV_ROOT/md/NVRAM/NVD_DATA/NLCA_001"
    rm -f "$NV_ROOT/md/NVRAM/NVD_DATA/NR11_001" "$NV_ROOT/md/NVRAM/NVD_DATA/D2A0"*
fi

if command -v mipc_wan_cli >/dev/null 2>&1; then
    mipc_wan_cli --at_cmd 'AT+QUIMSLOT=1' >/dev/null 2>&1 || true
    mipc_wan_cli --at_cmd 'AT+ESMLCK=0,0,"50603202"' >/dev/null 2>&1 || true
    mipc_wan_cli --at_cmd 'AT+ESMLCK=2,0,"50603202"' >/dev/null 2>&1 || true
    mipc_wan_cli --at_cmd 'AT+ESMLCK=0,3' >/dev/null 2>&1 || true
    mipc_wan_cli --at_cmd 'AT+ESMLCK=2,3' >/dev/null 2>&1 || true
fi

sync
if [ -n "$TEMP_NV_MNT" ]; then
    umount "$TEMP_NV_MNT" 2>/dev/null || true
    rmdir "$TEMP_NV_MNT" 2>/dev/null || true
fi

echo ""
echo "=== [阶段 3/5] 部署 /data 与 /overlay 无加密全开放运行环境 (作者 ID: macyoe) ==="
install_data_files() {
    target_data="$1"
    mkdir -p "$target_data/golden_nv_backup" "$target_data/crash_logs"
    cp -f "$PKG_DIR/nvdata_patch/NL06_001_patched" "$target_data/NL06_001_patched"
    cp -f "$PKG_DIR/nvdata_patch/NLCA_001_2cc" "$target_data/NLCA_001_2cc"
    cp -f "$PKG_DIR/nvdata_patch/n41_derived_rx.profile" "$target_data/n41_derived_rx.profile"
    cp -f "$PKG_DIR/nvdata_patch/nvmem_11_1.bin" "$target_data/nvmem_11_1.bin"
    cp -f "$PKG_DIR/nvdata_patch/slot_a_watchdog_main.sh" "$target_data/slot_a_watchdog_main.sh"
    cp -f "$PKG_DIR/nvdata_patch/slot_b_watchdog_main.sh" "$target_data/slot_b_watchdog_main.sh"
    chmod 755 "$target_data/slot_a_watchdog_main.sh" "$target_data/slot_b_watchdog_main.sh"
    cp -f "$PKG_DIR/nvdata_patch/golden_nv_backup/misc_slot_a.bin" "$target_data/golden_nv_backup/misc_slot_a.bin"
    cp -f "$PKG_DIR/nvdata_patch/golden_nv_backup/misc_slot_b.bin" "$target_data/golden_nv_backup/misc_slot_b.bin"
    cp -f "$PKG_DIR/nvdata_patch/golden_nv_backup/misc_slot_a.bin" "$target_data/golden_nv_backup/misc_current_slot_a.bin"
    echo 0 > "$target_data/slot_a_fail_count"
    echo 0 > "$target_data/slot_b_fail_count"
    rm -rf "$target_data/air6-nr" "$target_data/air6-nr.disabled"
}

ensure_open_ssh_overlay() {
    ov_dir="$1"
    mkdir -p "$ov_dir/etc/config" "$ov_dir/etc/init.d" "$ov_dir/etc/rc.d" "$ov_dir/etc/modules.d" "$ov_dir/usr/lib/air6-nr"
    rm -f "$ov_dir/etc/air6-nr.disabled"
    if [ -f "$ov_dir/usr/lib/air6-nr/start.sh" ]; then
        sed -i '/air6-ota-core/d' "$ov_dir/usr/lib/air6-nr/start.sh" 2>/dev/null || true
        sed -i 's/\[ ! -e "\$state\/disabled" \]/rm -f "\$state\/disabled" \/etc\/air6-nr.disabled 2>\/dev\/null; [ ! -e "\/var\/run\/.never_disable_nr" ]/' "$ov_dir/usr/lib/air6-nr/start.sh" 2>/dev/null || true
        sed -i 's/kill "\$p" 2>\/dev\/null/kill -9 "\$p" 2>\/dev\/null; killall -9 mipc_wan_cli 2>\/dev\/null || true/g' "$ov_dir/usr/lib/air6-nr/start.sh" 2>/dev/null || true
        chmod 755 "$ov_dir/usr/lib/air6-nr/start.sh"
    fi
    if [ -f "$ov_dir/usr/sbin/air6-netwatch" ]; then
        sed -i 's/kill "\$p" 2>\/dev\/null/kill -9 "\$p" 2>\/dev\/null; killall -9 mipc_wan_cli 2>\/dev\/null || true/g' "$ov_dir/usr/sbin/air6-netwatch" 2>/dev/null || true
        chmod 755 "$ov_dir/usr/sbin/air6-netwatch"
    fi
    [ -f "$ov_dir/etc/modules.d/70-hw_nat" ] || echo hw_nat > "$ov_dir/etc/modules.d/70-hw_nat"
    cat > "$ov_dir/etc/config/dropbear" <<'EOF_DBCFG'
config dropbear
	option enable '1'
	option PasswordAuth 'on'
	option RootPasswordAuth 'on'
	option Port '22'
EOF_DBCFG
    chmod 600 "$ov_dir/etc/config/dropbear"
    cat > "$ov_dir/etc/init.d/dropbear" <<'EOF_DBINIT'
#!/bin/sh /etc/rc.common
# Copyright (C) 2006-2010 OpenWrt.org
# Copyright (C) 2006 Carlos Sobrinho

START=19
STOP=50

USE_PROCD=1
PROG=/usr/sbin/dropbear
NAME=dropbear
PIDCOUNT=0

extra_command "killclients" "Kill ${NAME} processes except servers and yourself"

_dropbearkey()
{
	/usr/bin/dropbearkey "$@" 0<&- 1>&- 2>&-
}

# $1 - host key file name
hk_verify()
{
	[ -f "$1" ] || return 1
	[ -s "$1" ] || return 2
	_dropbearkey -y -f "$1" || return 3
	return 0
}

# $1 - hk_verify() return code
hk_errmsg()
{
	case "$1" in
	0) ;;
	1) echo "file does not exist" ;;
	2) echo "file has zero length" ;;
	3) echo "file is not valid host key or not supported" ;;
	*) echo "unknown error" ;;
	esac
}

# $1 - config option
# $2 - host key file name
hk_config()
{
	local x m
	hk_verify "$2"; x=$?
	case "$x" in
	0)	procd_append_param command -r "$2"
		;;
	*)	m=$(hk_errmsg "$x")
		logger -t "${NAME}" -p daemon.warn \
		  "option '$1', value '$2': $m, skipping"
		;;
	esac
}

# $1 - host key file name
hk_config__keyfile()
{
	hk_config 'keyfile' "$1"
}

hk_generate_as_needed()
{
	local kdir kgen ktype tdir kcount tfile
	kdir='/etc/dropbear'

	kgen=''
	for ktype in ed25519 ecdsa rsa; do
		hk_verify "${kdir}/dropbear_${ktype}_host_key" && continue

		kgen="${kgen} ${ktype}"
	done

	[ -z "${kgen}" ] && return

	tdir=$(mktemp -d); chmod 0700 "${tdir}"

	kcount=0
	for ktype in ${kgen}; do
		tfile="${tdir}/dropbear_${ktype}_host_key"

		if ! _dropbearkey -t ${ktype} -f "${tfile}"; then
			# unsupported key type
			rm -f "${tfile}"
			continue
		fi

		kcount=$((kcount+1))
	done

	if [ ${kcount} -ne 0 ]; then
		mkdir -p "${kdir}"; chmod 0700 "${kdir}"; chown root "${kdir}"
		mv -f "${tdir}/"* "${kdir}/"
	fi

	rm -rf "${tdir}"
}

append_ports()
{
	local ipaddrs="$1"
	local port="$2"

	[ -z "$ipaddrs" ] && {
		procd_append_param command -p "$port"
		return
	}

	for addr in $ipaddrs; do
		procd_append_param command -p "$addr:$port"
	done
}

validate_section_dropbear()
{
	uci_load_validate dropbear dropbear "$1" "$2" \
		'PasswordAuth:bool:1' \
		'enable:bool:1' \
		'Interface:string' \
		'GatewayPorts:bool:0' \
		'ForceCommand:string' \
		'RootPasswordAuth:bool:1' \
		'RootLogin:bool:1' \
		'rsakeyfile:file' \
		'keyfile:list(file)' \
		'BannerFile:file' \
		'Port:port:22' \
		'SSHKeepAlive:uinteger:300' \
		'IdleTimeout:uinteger:0' \
		'MaxAuthTries:uinteger:3' \
		'RecvWindowSize:uinteger:0' \
		'mdns:bool:1'
}

dropbear_instance()
{
	local ipaddrs

	[ "$2" = 0 ] || {
		echo "validation failed"
		return 1
	}

	[ -n "${Interface}" ] && {
		[ -n "${BOOT}" ] && return 0

		network_get_ipaddrs_all ipaddrs "${Interface}" || {
			echo "interface ${Interface} has no physdev or physdev has no suitable ip"
			return 1
		}
	}

	[ "${enable}" = "0" ] && return 1
	PIDCOUNT="$(( ${PIDCOUNT} + 1))"
	local pid_file="/var/run/${NAME}.${PIDCOUNT}.pid"

	# Increase default receive window size to increase
	# throughput on high latency links
	if [ "${RecvWindowSize}" -eq "0" ]; then
		RecvWindowSize="262144"
	fi

	procd_open_instance
	#quectel default stop dropbear service
	procd_set_param command "$PROG" -F -P "$pid_file"
	[ "${PasswordAuth}" -eq 0 ] && procd_append_param command -s
	[ "${GatewayPorts}" -eq 1 ] && procd_append_param command -a
	[ -n "${ForceCommand}" ] && procd_append_param command -c "${ForceCommand}"
	[ "${RootPasswordAuth}" -eq 0 ] && procd_append_param command -g
	[ "${RootLogin}" -eq 0 ] && procd_append_param command -w
	if [ -n "${rsakeyfile}" ]; then
		logger -t ${NAME} -p daemon.warn \
			"option 'rsakeyfile' is considered to be deprecated and" \
			"will be removed in future releases, use 'keyfile' instead"
		hk_config 'rsakeyfile' "${rsakeyfile}"
	fi
	config_list_foreach "$1" "keyfile" hk_config__keyfile
	[ -n "${BannerFile}" ] && procd_append_param command -b "${BannerFile}"
	append_ports "${ipaddrs}" "${Port}"
	[ "${IdleTimeout}" -ne 0 ] && procd_append_param command -I "${IdleTimeout}"
	[ "${SSHKeepAlive}" -ne 0 ] && procd_append_param command -K "${SSHKeepAlive}"
	[ "${MaxAuthTries}" -ne 0 ] && procd_append_param command -T "${MaxAuthTries}"
	[ "${RecvWindowSize}" -gt 0 -a "${RecvWindowSize}" -le 1048576 ] && \
		procd_append_param command -W "${RecvWindowSize}"
	[ "${mdns}" -ne 0 ] && procd_add_mdns "ssh" "tcp" "$Port" "daemon=dropbear"
	procd_set_param respawn
	procd_close_instance
}

load_interfaces()
{
	config_get interface "$1" Interface
	config_get enable "$1" enable 1

	[ "${enable}" = "1" ] && interfaces=" ${interface} ${interfaces}"
}

boot()
{
	BOOT=1
	start "$@"
}

start_service()
{
	hk_generate_as_needed

	. /lib/functions.sh
	. /lib/functions/network.sh

	config_load "${NAME}"
	config_foreach validate_section_dropbear dropbear dropbear_instance
}

service_triggers()
{
	local interfaces

	procd_add_config_trigger "config.change" "dropbear" /etc/init.d/dropbear reload

	config_load "${NAME}"
	config_foreach load_interfaces dropbear

	[ -n "${interfaces}" ] && {
		for n in $interfaces ; do
			procd_add_interface_trigger "interface.*" $n /etc/init.d/dropbear reload
		done
	}

	procd_add_validation validate_section_dropbear
}

shutdown() {
	# close all open connections
	killall dropbear
}

killclients()
{
	local ignore=''
	local server
	local pid

	# if this script is run from inside a client session, then ignore that session
	pid="$$"
	while [ "${pid}" -ne 0 ]
	 do
		# get parent process id
		pid=$(cut -d ' ' -f 4 "/proc/${pid}/stat")
		[ "${pid}" -eq 0 ] && break

		# check if client connection
		grep -F -q -e "${PROG}" "/proc/${pid}/cmdline" && {
			append ignore "${pid}"
			break
		}
	done

	# get all server pids that should be ignored
	for server in $(cat /var/run/${NAME}.*.pid)
	 do
		append ignore "${server}"
	done

	# get all running pids and kill client connections
	local skip
	for pid in $(pidof "${NAME}")
	 do
		# check if correct program, otherwise process next pid
		grep -F -q -e "${PROG}" "/proc/${pid}/cmdline" || {
			continue
		}

		# check if pid should be ignored (servers, ourself)
		skip=0
		for server in ${ignore}
		 do
			if [ "${pid}" = "${server}" ]
			 then
				skip=1
				break
			fi
		done
		[ "${skip}" -ne 0 ] && continue

		# kill process
		echo "${initscript}: Killing ${pid}..."
		kill -KILL ${pid}
	done
}
EOF_DBINIT
    chmod 755 "$ov_dir/etc/init.d/dropbear"
    ln -sfn ../init.d/dropbear "$ov_dir/etc/rc.d/S19dropbear"
    ln -sfn ../init.d/dropbear "$ov_dir/etc/rc.d/K50dropbear"
    if [ -f "$ov_dir/etc/init.d/air6-nr" ] || [ -f "$ROM_TOOLS/etc/init.d/air6-nr" ]; then
        ln -sfn ../init.d/air6-nr "$ov_dir/etc/rc.d/S98air6-nr"
        ln -sfn ../init.d/air6-nr "$ov_dir/etc/rc.d/K10air6-nr"
    fi
    if [ -f "$ov_dir/etc/init.d/air6-netwatch" ] || [ -f "$ROM_TOOLS/etc/init.d/air6-netwatch" ]; then
        ln -sfn ../init.d/air6-netwatch "$ov_dir/etc/rc.d/S99air6-netwatch"
        ln -sfn ../init.d/air6-netwatch "$ov_dir/etc/rc.d/K10air6-netwatch"
    fi

    # Ensure native :50051 Modem WebUI (wind-server) starts reliably after atcid (:17171) & stays alive
    mkdir -p "$ov_dir/usr/libexec" "$ov_dir/www/wind"
    cat > "$ov_dir/etc/config/air6_wind" <<'EOF_AWIND'
config wind 'main'
	option enabled '1'
	option config '/etc/config/wind.json'
EOF_AWIND
    chmod 644 "$ov_dir/etc/config/air6_wind"
    cat > "$ov_dir/usr/libexec/air6-wind-start" <<'EOF_WSTART'
#!/bin/sh
i=0
while [ "$i" -lt 45 ]; do
	if pidof atcid >/dev/null 2>&1 && netstat -lnt 2>/dev/null | grep -q ':17171 '; then
		break
	fi
	sleep 1
	i=$((i + 1))
done
mkdir -p /etc/wind
exec /usr/bin/wind-server -c "${1:-/etc/config/wind.json}" -dir /etc/wind
EOF_WSTART
    chmod 755 "$ov_dir/usr/libexec/air6-wind-start"
    cat > "$ov_dir/etc/init.d/wind" <<'EOF_WINIT'
#!/bin/sh /etc/rc.common
START=99
STOP=10
USE_PROCD=1
start_service() {
	mkdir -p /etc/wind
	procd_open_instance
	procd_set_param command /usr/libexec/air6-wind-start /etc/config/wind.json
	procd_set_param respawn 3600 3 0
	procd_set_param stdout 1
	procd_set_param stderr 1
	procd_close_instance
}
EOF_WINIT
    chmod 755 "$ov_dir/etc/init.d/wind"
    rm -f "$ov_dir/etc/rc.d/S95wind" "$ov_dir/etc/rc.d/K10wind"
    ln -sfn ../init.d/wind "$ov_dir/etc/rc.d/S99wind"
    ln -sfn ../init.d/wind "$ov_dir/etc/rc.d/K10wind"
    cat > "$ov_dir/www/wind/index.html" <<'EOF_WHTML'
<!doctype html><html><head><meta charset="utf-8"><script>location.replace(location.protocol+"//"+location.hostname+":50051/");</script></head><body></body></html>
EOF_WHTML
    chmod 644 "$ov_dir/www/wind/index.html"

    mkdir -p "$ov_dir/etc/uci-defaults"
    cat > "$ov_dir/etc/uci-defaults/99-air6-expand-overlay" <<'EOF_EXPAND_OV'
#!/bin/sh
rm -f /data/air6-nr/disabled /etc/air6-nr.disabled 2>/dev/null || true
for ldev in $(awk '$2 == "/overlay" && $1 ~ /^\/dev\/loop/ {print $1}' /proc/mounts); do
	resize2fs "$ldev" >/dev/null 2>&1 || true
done
if uci -q get network.lan_compat >/dev/null 2>&1; then
	if ! uci -q get firewall.@zone[0].network 2>/dev/null | tr ' ' '\n' | grep -qx 'lan_compat'; then
		uci -q add_list firewall.@zone[0].network='lan_compat'
		uci -q commit firewall
	fi
	uci -q set dhcp.@dnsmasq[0].nonwildcard='0'
	uci -q set dhcp.@dnsmasq[0].localservice='0'
	uci -q commit dhcp
fi
exit 0
EOF_EXPAND_OV
    chmod 755 "$ov_dir/etc/uci-defaults/99-air6-expand-overlay"

    cat > "$ov_dir/etc/rc.local" <<'EOF_RCLOCAL'
#!/bin/sh
rm -f /data/air6-nr/disabled /etc/air6-nr.disabled 2>/dev/null || true
if uci -q get network.lan_compat >/dev/null 2>&1 && ! uci -q get firewall.@zone[0].network 2>/dev/null | tr ' ' '\n' | grep -qx 'lan_compat'; then
	uci -q add_list firewall.@zone[0].network='lan_compat'
	uci -q commit firewall
	/etc/init.d/firewall reload >/dev/null 2>&1 || true
fi
exit 0
EOF_RCLOCAL
    chmod 755 "$ov_dir/etc/rc.local"
}

ROOTFS_EXP_SHA="6417103f204027541870a7a8aeb683b5e699071942171deac528b55123578917"
ROOTFS_SIZE=113483776

echo "  -> 正在解压目标 rootfs 镜像并挂载内置工具链 (兼容无 mkfs.ext4 的第三方固件) ..."
RAW_ROOTFS_TMP="/tmp/_open_rootfs_$$.raw"
stream_gz "$PKG_DIR/images/rootfs.img.gz" > "$RAW_ROOTFS_TMP"
rm -f "$PKG_DIR"/images/rootfs.img.gz*
got_pre_sha="$(sha256sum "$RAW_ROOTFS_TMP" | awk '{print $1}')"
if [ "$got_pre_sha" != "$ROOTFS_EXP_SHA" ]; then
    echo "[FATAL] 目标 rootfs 解压校验失败: 期望 $ROOTFS_EXP_SHA 实际 $got_pre_sha" >&2
    exit 1
fi

ROM_TOOLS="/tmp/_rom_tools_$$"
mkdir -p "$ROM_TOOLS"
[ -c /dev/loop-control ] || mknod /dev/loop-control c 10 237 2>/dev/null || true
for lnum in 2 3 4 5 6 7; do
    [ -b "/dev/loop$lnum" ] || mknod "/dev/loop$lnum" b 7 "$lnum" 2>/dev/null || true
done
ROM_LOOP=""
if ! mount -t squashfs -o loop,ro "$RAW_ROOTFS_TMP" "$ROM_TOOLS" 2>/dev/null; then
    for lcand in /dev/loop7 /dev/loop6 /dev/loop5 /dev/loop4 /dev/loop3 /dev/loop2; do
        if losetup "$lcand" "$RAW_ROOTFS_TMP" 2>/dev/null && mount -t squashfs -o ro "$lcand" "$ROM_TOOLS" 2>/dev/null; then
            ROM_LOOP="$lcand"
            break
        fi
        losetup -d "$lcand" 2>/dev/null || true
    done
fi
if [ ! -x "$ROM_TOOLS/usr/sbin/mke2fs" ] || [ ! -f "$ROM_TOOLS/lib/libc.so" ]; then
    echo "[FATAL] 无法挂载内置 rootfs 工具链 ($ROM_TOOLS)" >&2
    exit 1
fi

rom_exec() {
    bin_rel="$1"; shift
    "$ROM_TOOLS/lib/libc.so" --library-path "$ROM_TOOLS/lib:$ROM_TOOLS/usr/lib" "$ROM_TOOLS/$bin_rel" "$@"
}

extract_overlay_tar() {
    dest_dir="$1"
    tar_excl="/tmp/_tar_excl_$$"
    cat > "$tar_excl" <<'EOF_TEXCL'
S98air6-nr
K10air6-nr
S99air6-netwatch
K10air6-netwatch
./etc/rc.d/S98air6-nr
./etc/rc.d/K10air6-nr
./etc/rc.d/S99air6-netwatch
./etc/rc.d/K10air6-netwatch
etc/rc.d/S98air6-nr
etc/rc.d/K10air6-nr
etc/rc.d/S99air6-netwatch
etc/rc.d/K10air6-netwatch
EOF_TEXCL
    stream_gz "$PKG_DIR/overlay/overlay_open.tar.gz" | rom_exec bin/busybox tar -xpf - -X "$tar_excl" -C "$dest_dir"
    rm -f "$tar_excl"
}

OV_LOOP_CUR="$(awk '$2 == "/overlay" && $1 ~ /^\/dev\/loop[0-9]+$/ {print $1; exit}' /proc/mounts)"
OV_FS_TYPE="$(awk '$2 == "/overlay" {print $3; exit}' /proc/mounts)"
OV_LOOP_NAME="${OV_LOOP_CUR#/dev/}"
OV_BACKING=""
OV_OFFSET=""
if [ -n "$OV_LOOP_NAME" ] && [ -f "/sys/class/block/$OV_LOOP_NAME/loop/backing_file" ]; then
    OV_BACKING="$(cat "/sys/class/block/$OV_LOOP_NAME/loop/backing_file" 2>/dev/null || true)"
    OV_OFFSET="$(cat "/sys/class/block/$OV_LOOP_NAME/loop/offset" 2>/dev/null || true)"
fi

OVERLAY_LIVE_SWAP=0
DEFER_P43_FORMAT=0
STAGE_DATA=""
STAGE_OV=""
OFF=268435456
P43_SECT="$(cat /sys/class/block/mmcblk0p43/size)"
TAIL_SECT=$((P43_SECT - OFF / 512))
WANT_OV_BLOCKS=$((TAIL_SECT * 512 / 4096))

if [ "$OV_FS_TYPE" = "ext4" ] && [ "$OV_BACKING" = "/dev/mmcblk0p43" ] && [ "$OV_OFFSET" = "268435456" ] && \
   grep -q "^/dev/mmcblk0p43 /data ext4 " /proc/mounts && [ -d /overlay/upper ]; then
    install_data_files "/data"
    rm -rf /overlay/upper_new
    mkdir -p /overlay/upper_new
    extract_overlay_tar "/overlay/upper_new"
    rm -rf "$PKG_DIR/overlay"
    ensure_open_ssh_overlay "/overlay/upper_new"
    OVERLAY_LIVE_SWAP=1
    echo "  [OK] /overlay/upper_new 预解压就绪"
else
    STAGE_DATA="/tmp/_stage_data_$$"
    rm -rf "$STAGE_DATA"
    mkdir -p "$STAGE_DATA"
    install_data_files "$STAGE_DATA"

    STAGE_OV="/tmp/_stage_ov_$$"
    rm -rf "$STAGE_OV"
    mkdir -p "$STAGE_OV/upper" "$STAGE_OV/work"
    ln -sfn 2 "$STAGE_OV/.fs_state"
    extract_overlay_tar "$STAGE_OV/upper"
    rm -rf "$PKG_DIR/overlay"
    ensure_open_ssh_overlay "$STAGE_OV/upper"

    for mp in $(awk '$1 == "/dev/mmcblk0p43" && $2 != "/" && $2 != "/overlay" {print $2}' /proc/mounts); do
        umount "$mp" 2>/dev/null || umount -l "$mp" 2>/dev/null || true
    done

    DEFER_P43_FORMAT=1
    if ! awk '$1 == "/dev/mmcblk0p43" && ($2 == "/" || $2 == "/overlay") {f=1} END {exit !f}' /proc/mounts && \
       [ "$OV_BACKING" != "/dev/mmcblk0p43" ]; then
        if rom_exec usr/sbin/mke2fs -t ext4 -F -q -b 4096 -O ^orphan_file -E offset=268435456,nodiscard -L rootfs_data -d "$STAGE_OV" /dev/mmcblk0p43 "$WANT_OV_BLOCKS" 2>/dev/null && \
           rom_exec usr/sbin/mke2fs -t ext4 -F -q -b 4096 -O ^orphan_file -E nodiscard -L user_data -d "$STAGE_DATA" /dev/mmcblk0p43 65536 2>/dev/null; then
            rm -rf "$STAGE_DATA" "$STAGE_OV"
            DEFER_P43_FORMAT=0
            sync
            echo "  [OK] 已使用内置 mke2fs 完成 mmcblk0p43 (/data 256MB + /overlay 满容量) 格式化部署！"
        fi
    fi
    if [ "$DEFER_P43_FORMAT" = "1" ]; then
        echo "  [INFO] mmcblk0p43 当前被旧固件根挂载占用，已暂存数据，将于阶段 5 原子写入"
    fi
fi

echo ""
echo "=== [阶段 4/5] 刷写 A/B 双槽位固件、签名基带与 qraw (DRDI Set 8) ==="
umount /mnt/vendor/mdota 2>/dev/null || umount -l /mnt/vendor/mdota 2>/dev/null || true
umount /mnt/vendor/mdota2 2>/dev/null || umount -l /mnt/vendor/mdota2 2>/dev/null || true
for mp in $(awk '$1 ~ /^\/dev\/mmcblk0p(1|7|8|9|10|14|15|16|17|18|19|20|21|22|23|24|25|26|27|28|29|30|31|32|33|34|35|36|37|38|39|42)$/ && $2 != "/" && $2 != "/rom" && $2 != "/overlay" {print $2}' /proc/mounts); do
    umount "$mp" 2>/dev/null || umount -l "$mp" 2>/dev/null || true
done

CMDLINE_STR="$(cat /proc/cmdline 2>/dev/null || true)"
ACTIVE_ROM_DEV="$(printf '%s\n' "$CMDLINE_STR" | sed -n 's/.*root=\(\/dev\/mmcblk0p[0-9][0-9]*\).*/\1/p' | head -n 1)"
if [ -z "$ACTIVE_ROM_DEV" ]; then
    ACTIVE_ROM_DEV="$(awk '$2 == "/rom" && $1 ~ /^\/dev\/mmcblk0p/ {print $1; exit}' /proc/mounts)"
fi
if [ -z "$ACTIVE_ROM_DEV" ]; then
    ACTIVE_ROM_DEV="$(awk '$2 == "/" && $1 ~ /^\/dev\/mmcblk0p/ {print $1; exit}' /proc/mounts)"
fi
if [ -z "$ACTIVE_ROM_DEV" ]; then
    case "$CMDLINE_STR" in
        *bootslot=b*) ACTIVE_ROM_DEV="/dev/mmcblk0p39" ;;
        *bootslot=a*) ACTIVE_ROM_DEV="/dev/mmcblk0p26" ;;
    esac
fi

fast_read_bytes() {
    dev="$1"; total="$2"
    mb=$((total / 1048576)); rem=$((total % 1048576))
    [ "$mb" -gt 0 ] && dd if="$dev" bs=1048576 count="$mb" 2>/dev/null
    [ "$rem" -gt 0 ] && dd if="$dev" bs=1048576 skip="$mb" count=1 2>/dev/null | head -c "$rem"
}

flash_and_verify() {
    img_name="$1"; raw_size="$2"; exp_sha="$3"; shift 3
    for dev in "$@"; do
        cur_sha="$(fast_read_bytes "$dev" "$raw_size" | sha256sum | awk '{print $1}')"
        if [ "$cur_sha" = "$exp_sha" ]; then
            echo "  [SKIP] $dev ($img_name) SHA-256 已一致"
            continue
        fi
        printf "  [WRITE] %-14s -> %-16s ... " "$img_name" "$dev"
        stream_gz "$PKG_DIR/images/${img_name}.img.gz" | dd of="$dev" bs=1048576 conv=fsync 2>/dev/null
        got_sha="$(fast_read_bytes "$dev" "$raw_size" | sha256sum | awk '{print $1}')"
        if [ "$got_sha" != "$exp_sha" ]; then
            echo "FAILED!"
            echo "[FATAL] $dev 写入校验失败: 期望 $exp_sha 实际 $got_sha" >&2
            exit 1
        fi
        echo "OK"
    done
}

flash_and_verify mcf1         8388608   7ef0bd825cd75de652c1a2362bad2354c48bed632924f0d731f8aff8e2e9e36e /dev/mmcblk0p7  /dev/mmcblk0p9
flash_and_verify mcf2         8388608   9d35e93660f1976f21bd119a4475d0c199ec3506c54a125f00264e8a21047dd8 /dev/mmcblk0p8  /dev/mmcblk0p10
flash_and_verify connsys_gnss 8388608   094021356d3d9691d183bfc4fd9fce9fe9a2a5a8876dae0cf02c4e2848c7ec92 /dev/mmcblk0p14 /dev/mmcblk0p27
flash_and_verify md1img       83886080  434b0a1ebb729f7a0db84a92a1986c71a3a00587f2c1a8b75fa2d73e3a826caf /dev/mmcblk0p15
flash_and_verify md1dsp       10485760  dcfd88be7b0c2a75cdaf8168f30ff50b4a8d13d63efe09d194f48136f2f5d1f7 /dev/mmcblk0p16
flash_and_verify md1img_b     67093568  1b16dc7b06bde578b712c0bd053e2270b8c4e3832d343f0b66adb05480080e7e /dev/mmcblk0p28
flash_and_verify md1dsp_b     6507888   3fc795f2e76f3bd59b11ccef1ead005a74c8235be20f41a9c97557df7663427c /dev/mmcblk0p29
flash_and_verify spmfw        1048576   286ac061d308da493e50d3ed362cc6e362a90e5c595c6d5b7e12bc0de917a798 /dev/mmcblk0p17 /dev/mmcblk0p30
flash_and_verify pi_img       1048576   7f9b4b1ea6e5fa3b88f81eeae2a4a91a0e3887df38ea3af632c9f6b5599bbfec /dev/mmcblk0p18 /dev/mmcblk0p31
flash_and_verify dpm          1048576   c0886660869c93831c21ca8d77d26b7f68f0aa4a8f255157b9bfaa41075a8eec /dev/mmcblk0p19 /dev/mmcblk0p32
flash_and_verify medmcu       1048576   954285d0cdca1c33b654713e313f10e83781d04c0b665a014012f65719c3d2db /dev/mmcblk0p20 /dev/mmcblk0p33
flash_and_verify sspm         1048576   05e658564d3a682843bec76ea827d5db4185dabcc43d96616ccdaf3090614e41 /dev/mmcblk0p21 /dev/mmcblk0p34
flash_and_verify mcupm        1048576   2c67a4cdcd30a3aa95eeff9fb2c2b1b563c36de4babfc5eda52f2a5f7399d378 /dev/mmcblk0p22 /dev/mmcblk0p35
flash_and_verify lk           1048576   ae3fd4b9dd1b9eaa2860ca9d685d0b3b7138e60fda70a9776ea34622b5de3210 /dev/mmcblk0p23 /dev/mmcblk0p36
flash_and_verify tee          1048576   c32c04c509bb5f601f1ec35006fb848dcbc42d821d994938baaf722dbb4eb0b2 /dev/mmcblk0p24 /dev/mmcblk0p37
flash_and_verify boot         33554432  e30ed1b58fa0dd990f52f528861cb5fe878b167ea2542c381825f88a5daf8a02 /dev/mmcblk0p25 /dev/mmcblk0p38
flash_and_verify qraw         3145728   bcb0495b56d1cb623a08cb7cff26b6ccf5010869567fbbd16000be1b1a2be239 /dev/mmcblk0p42

DEFERRED_ROM_DEV=""

for rdev in /dev/mmcblk0p26 /dev/mmcblk0p39; do
    cur_rsha="$(fast_read_bytes "$rdev" "$ROOTFS_SIZE" | sha256sum | awk '{print $1}')"
    if [ "$cur_rsha" = "$ROOTFS_EXP_SHA" ]; then
        echo "  [SKIP] $rdev (rootfs) SHA-256 已一致"
    elif [ "$rdev" = "$ACTIVE_ROM_DEV" ]; then
        DEFERRED_ROM_DEV="$rdev"
    else
        printf "  [WRITE] %-14s -> %-16s ... " "rootfs" "$rdev"
        dd if="$RAW_ROOTFS_TMP" of="$rdev" bs=1048576 conv=fsync 2>/dev/null
        got_rsha="$(fast_read_bytes "$rdev" "$ROOTFS_SIZE" | sha256sum | awk '{print $1}')"
        [ "$got_rsha" = "$ROOTFS_EXP_SHA" ] || { echo "FAILED!"; exit 1; }
        echo "OK"
    fi
done

echo ""
echo "=== [阶段 5/5] 原子初始化 /data+/overlay 并写入引导控制分区 (misc) ==="
RAW_MISC_TMP="/tmp/_open_misc_$$.raw"
stream_gz "$PKG_DIR/images/misc.img.gz" > "$RAW_MISC_TMP"
MISC_EXP_SHA="d787764ffd29fff5dc0a6198daeab691014e43f4744fb5232dca37232170d7d4"
got_misc_pre="$(sha256sum "$RAW_MISC_TMP" | awk '{print $1}')"
if [ "$got_misc_pre" != "$MISC_EXP_SHA" ]; then
    echo "[FATAL] misc 镜像解压校验失败: $got_misc_pre" >&2
    exit 1
fi
rm -rf "$PKG_DIR/images" "$PKG_DIR/nvdata_patch" 2>/dev/null || true

RAMROOT="/tmp/_ramroot_$$"
mkdir -p "$RAMROOT"
cp -Lf "$ROM_TOOLS/bin/busybox" "$RAMROOT/busybox"
cp -Lf "$ROM_TOOLS/usr/sbin/mke2fs" "$RAMROOT/mke2fs"
cp -Lf "$ROM_TOOLS/lib/libc.so" "$RAMROOT/libc.so"
chmod 755 "$RAMROOT/busybox" "$RAMROOT/mke2fs" "$RAMROOT/libc.so"
for slib in \
    "$ROM_TOOLS"/lib/ld-musl-*.so* \
    "$ROM_TOOLS/lib/libgcc_s.so.1" \
    "$ROM_TOOLS/usr/lib/libext2fs.so.2" \
    "$ROM_TOOLS/usr/lib/libcom_err.so.0" \
    "$ROM_TOOLS/usr/lib/libblkid.so.1" \
    "$ROM_TOOLS/usr/lib/libuuid.so.1" \
    "$ROM_TOOLS/usr/lib/libe2p.so.2"; do
    [ -e "$slib" ] && cp -Lf "$slib" "$RAMROOT/$(basename "$slib")"
done
if [ -x /sbin/upgraded ]; then
    cp -Lf /sbin/upgraded "$RAMROOT/upgraded" 2>/dev/null || true
    for ulib in /lib/libubox.so* /lib/libubus.so* /lib/libblobmsg_json.so* /usr/lib/libubox.so* /usr/lib/libubus.so*; do
        [ -e "$ulib" ] && cp -Lf "$ulib" "$RAMROOT/$(basename "$ulib")" 2>/dev/null || true
    done
fi

umount "$ROM_TOOLS" 2>/dev/null || umount -l "$ROM_TOOLS" 2>/dev/null || true
[ -n "$ROM_LOOP" ] && losetup -d "$ROM_LOOP" 2>/dev/null || true
rmdir "$ROM_TOOLS" 2>/dev/null || true

ram_bb() {
    "$RAMROOT/libc.so" --library-path "$RAMROOT" "$RAMROOT/busybox" "$@"
}

ram_mke2fs() {
    "$RAMROOT/libc.so" --library-path "$RAMROOT" "$RAMROOT/mke2fs" "$@"
}

NEED_STAGE2_P43=0
if [ "$OVERLAY_LIVE_SWAP" = "1" ]; then
    ram_bb rm -f /data/air6-nr/disabled /overlay/upper_new/etc/air6-nr.disabled 2>/dev/null || true
    ram_bb rm -rf /overlay/upper_old
    ram_bb mv /overlay/upper /overlay/upper_old
    ram_bb mv /overlay/upper_new /overlay/upper
    ram_bb rm -rf /overlay/upper_old /overlay/work
    ram_bb mkdir -p /overlay/work
    ram_bb ln -sfn 2 /overlay/.fs_state
elif [ "$DEFER_P43_FORMAT" = "1" ]; then
    echo "  -> 正在原子写入 /dev/mmcblk0p43 (/data + /overlay) ..."
    ram_bb umount /data 2>/dev/null || ram_bb umount -l /data 2>/dev/null || true
    ram_bb mount -o remount,ro /overlay 2>/dev/null || true
    if ram_mke2fs -t ext4 -F -F -q -b 4096 -O ^orphan_file -E offset=268435456,nodiscard -L rootfs_data -d "$STAGE_OV" /dev/mmcblk0p43 "$WANT_OV_BLOCKS" 2>/dev/null && \
       ram_mke2fs -t ext4 -F -F -q -b 4096 -O ^orphan_file -E nodiscard -L user_data -d "$STAGE_DATA" /dev/mmcblk0p43 65536 2>/dev/null; then
        ram_bb rm -rf "$STAGE_DATA" "$STAGE_OV"
        echo "  [OK] /dev/mmcblk0p43 (/data + /overlay) 原子格式化与部署完成"
    else
        ram_bb umount /overlay 2>/dev/null || ram_bb umount -l /overlay 2>/dev/null || true
        [ -n "$OV_LOOP_CUR" ] && ram_bb losetup -d "$OV_LOOP_CUR" 2>/dev/null || true
        if ram_mke2fs -t ext4 -F -F -q -b 4096 -O ^orphan_file -E offset=268435456,nodiscard -L rootfs_data -d "$STAGE_OV" /dev/mmcblk0p43 "$WANT_OV_BLOCKS" 2>/dev/null && \
           ram_mke2fs -t ext4 -F -F -q -b 4096 -O ^orphan_file -E nodiscard -L user_data -d "$STAGE_DATA" /dev/mmcblk0p43 65536 2>/dev/null; then
            ram_bb rm -rf "$STAGE_DATA" "$STAGE_OV"
            echo "  [OK] /dev/mmcblk0p43 (/data + /overlay) 卸载后原子部署完成"
        else
            NEED_STAGE2_P43=1
        fi
    fi
fi

NEED_STAGE2_ROM=0
if [ -n "$DEFERRED_ROM_DEV" ]; then
    printf "  [WRITE] %-14s -> %-16s ... " "rootfs(active)" "$DEFERRED_ROM_DEV"
    if ram_bb dd if="$RAW_ROOTFS_TMP" of="$DEFERRED_ROM_DEV" bs=1048576 conv=fsync 2>/dev/null; then
        echo "OK"
    else
        echo "DEFER_STAGE2"
        NEED_STAGE2_ROM=1
    fi
fi

if [ "$NEED_STAGE2_P43" = "1" ] || [ "$NEED_STAGE2_ROM" = "1" ]; then
    if [ -x "$RAMROOT/upgraded" ] && command -v ubus >/dev/null 2>&1; then
        ln -sfn . "$RAMROOT/sbin"
        ln -sfn . "$RAMROOT/bin"
        ln -sfn . "$RAMROOT/lib"
        mkdir -p "$RAMROOT/usr"
        ln -sfn .. "$RAMROOT/usr/lib"
        ln -sfn .. "$RAMROOT/usr/sbin"
        ln -sfn busybox "$RAMROOT/sh"
        STAGE_DATA_REL="${STAGE_DATA#/tmp/}"
        STAGE_OV_REL="${STAGE_OV#/tmp/}"
        RAW_ROOTFS_REL="${RAW_ROOTFS_TMP#/tmp/}"
        RAW_MISC_REL="${RAW_MISC_TMP#/tmp/}"
        cat > "$RAMROOT/stage2_dd.sh" <<EOF_S2
#!/bin/sh
BB="/busybox"; MKE="/mke2fs"; TMPD="/tmp"
[ -x "$RAMROOT/busybox" ] && BB="$RAMROOT/libc.so --library-path $RAMROOT $RAMROOT/busybox" && MKE="$RAMROOT/libc.so --library-path $RAMROOT $RAMROOT/mke2fs"
\$BB sleep 2
\$BB umount /overlay /rom /data 2>/dev/null || \$BB umount -l /overlay /rom /data 2>/dev/null || true
for ldev in /dev/loop0 /dev/loop1 /dev/loop2 /dev/loop3; do
    \$BB losetup -d "\$ldev" 2>/dev/null || true
done
if [ "$NEED_STAGE2_P43" = "1" ]; then
    \$MKE -t ext4 -F -F -q -b 4096 -O ^orphan_file -E offset=268435456,nodiscard -L rootfs_data -d "\$TMPD/$STAGE_OV_REL" /dev/mmcblk0p43 "$WANT_OV_BLOCKS" 2>/dev/null
    \$MKE -t ext4 -F -F -q -b 4096 -O ^orphan_file -E nodiscard -L user_data -d "\$TMPD/$STAGE_DATA_REL" /dev/mmcblk0p43 65536 2>/dev/null
    \$BB rm -rf "\$TMPD/$STAGE_DATA_REL" "\$TMPD/$STAGE_OV_REL"
fi
if [ "$NEED_STAGE2_ROM" = "1" ]; then
    \$BB dd if="\$TMPD/$RAW_ROOTFS_REL" of="$DEFERRED_ROM_DEV" bs=1048576 conv=fsync 2>/dev/null
fi
\$BB dd if="\$TMPD/$RAW_MISC_REL" of=/dev/mmcblk0p1 bs=524288 conv=fsync 2>/dev/null
\$BB rm -f "\$TMPD/$RAW_ROOTFS_REL" "\$TMPD/$RAW_MISC_REL"
\$BB sync
\$BB reboot -f
EOF_S2
        chmod 755 "$RAMROOT/stage2_dd.sh"
        echo "[SUCCESS] 原版 OpenWrt 23.05.5 满血版 (作者 ID: macyoe) 正在通过 procd 卸载根分区完成最终切换！"
        ubus call system sysupgrade "{\"prefix\":\"$RAMROOT\",\"path\":\"/tmp\",\"command\":\"/sh /stage2_dd.sh\"}" >/dev/null 2>&1 || true
        ram_bb sleep 10
        exit 0
    fi
    echo "[FATAL] 无法写入占用的根分区或 /dev/mmcblk0p43，且当前固件不支持 procd sysupgrade" >&2
    exit 1
fi

printf "  [WRITE] %-14s -> %-16s ... " "misc" "/dev/mmcblk0p1"
ram_bb dd if="$RAW_MISC_TMP" of=/dev/mmcblk0p1 bs=524288 conv=fsync 2>/dev/null
echo "OK"
ram_bb rm -f "$RAW_ROOTFS_TMP" "$RAW_MISC_TMP"

ram_bb sync
echo "[SUCCESS] 原版 OpenWrt 23.05.5 满血版 (作者 ID: macyoe) 刷入全部完成！"
if [ "$NO_REBOOT" != "1" ]; then
    ram_bb sleep 2
    ram_bb reboot -f
fi
