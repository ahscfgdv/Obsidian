## 结单收集日志SOP

### 适用场景

服务器硬件故障结单前，需通过 U 盘救援系统运行诊断脚本，收集各部件日志并随工单提交。

### 前置准备

- 准备已写入诊断脚本的 U 盘（如 KingstonDataTraveler 3.0），确认脚本包为 zip 或 tar 格式
- 登录 BMC 管理页面（示例：`https://10.10.10.10`），确认 `Health`、`Power` 状态正常，KVM 可连接
- 与派单人确认可以重启服务器

### 1. 重启服务器

1. 在 BMC 左侧菜单进入 `Operations → Server power operations`
2. 确认 `Boot settings override` 为 `None`（不设置永久启动覆盖），如需修改先点 `Save`
3. 在 `Reboot server` 处选择 `Power Cycle Server`（或按工单要求选 `Hard Reset Server`），点击 `Reboot`
4. 进入 `Operations → KVM` 观察开机自检过程

![BMC Server power operations 重启页面](D:/Project/Notes/工作/sop-images/01-bmc-power-operations.png)

![POST 自检与硬件信息](D:/Project/Notes/工作/sop-images/02-post-hardware.png)

### 2. 进入 BIOS 选择 U 盘启动

1. 开机 POST 阶段出现 `Press <F2> to Setup or <F6> to Boot Menu or <F12> to PXE Boot` 时，按 `F2` 进入 BIOS（或按 `F6` 直接进启动菜单）

![POST 阶段进 BIOS / 启动菜单按键提示](D:/Project/Notes/工作/sop-images/03-post-boot-keys.png)

2. 进入 `Aptio Setup - AMI` → `Save & Exit` 选项卡
3. 在 `Boot Override` 列表中选择 U 盘启动项，例如 `CD/DVD ROM: GIGABYTE ... Partition 1 (KingstonDataTraveler 3.00000)`
   - 该项为一次性启动覆盖，不会改动服务器原有启动顺序
   - 不要误选 `centos (P1: SAMSUNG ...)` 或 UEFI 网卡启动项
4. 回车确认，从 U 盘引导

![Aptio Setup → Save & Exit → Boot Override 选择 U 盘](D:/Project/Notes/工作/sop-images/04-bios-boot-override.png)

### 3. 进入 U 盘系统

1. 出现 `GRUB version 2.12` 启动菜单后，选择 `Tencent Rescue Diagnosis`（或按现场要求选择 `Tencent Rescue Diagnosis_shuishan`）
2. 默认高亮项会在 7 秒后自动执行，也可用方向键选择后回车
3. 等待进入命令行环境

![GRUB 启动菜单选择 Tencent Rescue Diagnosis](D:/Project/Notes/工作/sop-images/05-grub-rescue.png)

### 4. 挂载硬盘

进入系统后先挂载硬盘分区，脚本压缩包在挂载目录下：

```bash
mount /dev/sda1 /mnt
cd /mnt
ls
```

- 若提示找不到设备，先用 `lsblk` 确认实际分区名

### 5. 解压脚本包

在 `/mnt` 下用 `ls` 确认脚本包文件名，再按实际格式解压：

```bash
# zip 格式（本 U 盘常用）
unzip <脚本包>.zip

# tar 包
tar -xvf <脚本包>.tar

# tar.gz 包
tar -xzvf <脚本包>.tar.gz

# tar.bz2 包
tar -xjvf <脚本包>.tar.bz2

# 解压到指定目录
unzip <脚本包>.zip -d <目标目录>
tar -xvf <脚本包>.tar -C <目标目录>
```

### 6. 运行脚本收集日志

1. 进入解压后的脚本文件夹：`cd <脚本目录>`
2. 运行脚本（按脚本实际名称执行，如 `./<脚本名>.sh`；若无执行权限先 `chmod +x <脚本名>.sh`）
3. 脚本会逐项提示确认，输入 `y` 后回车；重复该操作，直到完成所有部件的检查
4. 脚本会输出一个日志文件，确认文件已生成且非空（输出路径以脚本提示为准）

### 7. 收尾

1. 收集完成后重启服务器，使其从原系统启动
2. 待服务器启动正常、BMC 状态恢复后，拔出并取走 U 盘
3. 将生成的日志文件按工单要求上传/提交，核对新旧件 SN 等信息后结单

### 注意事项

- 操作前确认工单允许重启，避免影响在线业务
- 粘贴维修标识，防止误碰其他在线设备与机柜 PDU
- 进 BIOS 时只做一次性 Boot Override，不修改永久启动项；收集完重启确认已回到原启动顺序
- 脚本文件名、日志输出路径以现场实际为准，提交前核对日志时间与工单一致
- U 盘用后及时归还，勿留在服务器 USB 口
