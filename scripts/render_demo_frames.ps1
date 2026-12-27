param(
    [Parameter(Mandatory = $true)]
    [string]$OutputDirectory
)

$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing
New-Item -ItemType Directory -Force -Path $OutputDirectory | Out-Null

$scenes = @(
    @{ state = 'NORMAL  正常巡检'; color = '#5BE0A0'; risk = '12'; temp = '27.4'; smoke = '4'; vision = 8; thermal = 5; smokeScore = 4; heartbeat = '在线'; title = '系统运行正常'; desc = 'MCU 持续监督传感器、心跳和急停输入。演示数据为仿真。'; caption = '正常巡检：持续观察，风险保持低位。'; camera = '可见光 · 固定巡检位'; event1 = '14:32:00  系统就绪'; event2 = '14:32:05  固定视角巡检'; event3 = '14:32:10  CAN-FD 心跳正常' },
    @{ state = 'SUSPECT  可疑复核'; color = '#FFC45B'; risk = '418'; temp = '29.1'; smoke = '6'; vision = 82; thermal = 18; smokeScore = 6; heartbeat = '在线'; title = '单一视觉线索，暂不升级告警'; desc = '视觉置信度升高，但热和环境证据较弱。动作由 MCU 校验。'; caption = '屏幕火焰干扰：证据不足，不触发高风险动作。'; camera = '候选目标 · 等待云台复核'; event1 = '14:33:02  检测到火焰状区域'; event2 = '14:33:03  风险进入 SUSPECT'; event3 = '14:33:04  请求主动复核' },
    @{ state = 'SUSPECT  主动复核'; color = '#FFC45B'; risk = '462'; temp = '31.6'; smoke = '7'; vision = 84; thermal = 31; smokeScore = 7; heartbeat = '在线'; title = '先检查安全条件，再执行复核'; desc = 'TTL、状态、心跳和互锁通过后，MCU 才接受云台动作。'; caption = '主动复核：云台转向后重新观察目标区域。'; camera = '云台复核 · PAN +18° / TILT -6°'; event1 = '14:33:04  MCU 安全校验通过'; event2 = '14:33:05  云台转向候选区域'; event3 = '14:33:06  等待第二视角' },
    @{ state = 'ALARM  告警'; color = '#FF788A'; risk = '824'; temp = '68.2'; smoke = '61'; vision = 93; thermal = 88; smokeScore = 61; heartbeat = '在线'; title = '多种线索持续一致，进入告警'; desc = 'MCU 产生声光告警并回报执行结果。负载状态为仿真。'; caption = '模拟火情：视觉、热和环境证据一致，升级为 ALARM。'; camera = '主动复核 · 第二视角确认'; event1 = '14:33:08  热点持续升温'; event2 = '14:33:09  烟雾趋势超过模拟基线'; event3 = '14:33:10  MCU 进入 ALARM' },
    @{ state = 'EMERGENCY  紧急'; color = '#FF6377'; risk = '951'; temp = '83.7'; smoke = '78'; vision = 97; thermal = 94; smokeScore = 78; heartbeat = '在线'; title = '高风险持续，进入 EMERGENCY'; desc = '执行器仍受急停硬件链路控制，界面不能绕过物理互锁。'; caption = '模拟风险继续上升：进入 EMERGENCY。'; camera = '主动复核 · 风险持续上升'; event1 = '14:33:11  高风险连续满足'; event2 = '14:33:12  升级至 EMERGENCY'; event3 = '14:33:12  低压演示输出请求' },
    @{ state = 'DEGRADED  降级运行'; color = '#FFC45B'; risk = '312'; temp = '37.2'; smoke = '18'; vision = 0; thermal = 52; smokeScore = 18; heartbeat = '超时'; title = 'AI 断连，旧动作建议失效'; desc = '链路超时后，系统提示降级并拒绝旧命令。'; caption = '模拟拔除 AI 通信：MCU 保留本地安全监督。'; camera = 'MCU 独立监控 · AI 断连'; event1 = '14:34:00  心跳超过 600 ms'; event2 = '14:34:01  旧动作按 TTL 过期'; event3 = '14:34:02  进入 DEGRADED' },
    @{ state = 'RECOVERY  恢复观察'; color = '#5BE0A0'; risk = '84'; temp = '29.8'; smoke = '8'; vision = 7; thermal = 11; smokeScore = 6; heartbeat = '已恢复'; title = '链路恢复，但不会重放旧动作'; desc = '连续有效心跳后恢复通信，风险下降仍需继续观察。'; caption = '恢复流程：重新同步状态，旧动作不会重放。'; camera = '固定巡检位 · 恢复观察'; event1 = '14:35:00  连续心跳恢复'; event2 = '14:35:01  读取 MCU 状态快照'; event3 = '14:35:05  进入恢复观察' }
)

$background = [System.Drawing.ColorTranslator]::FromHtml('#09111E')
$panel = [System.Drawing.ColorTranslator]::FromHtml('#111E30')
$panelAlt = [System.Drawing.ColorTranslator]::FromHtml('#142338')
$line = [System.Drawing.ColorTranslator]::FromHtml('#263A53')
$white = [System.Drawing.ColorTranslator]::FromHtml('#E8F0FB')
$muted = [System.Drawing.ColorTranslator]::FromHtml('#92A6BF')
$cyan = [System.Drawing.ColorTranslator]::FromHtml('#48D8E7')
$green = [System.Drawing.ColorTranslator]::FromHtml('#5BE0A0')
$amber = [System.Drawing.ColorTranslator]::FromHtml('#FFC45B')
$red = [System.Drawing.ColorTranslator]::FromHtml('#FF6377')
$fontFamily = 'Microsoft YaHei'

function Paint-Text($graphics, [string]$text, [float]$x, [float]$y, [float]$size, $color, [bool]$bold = $false) {
    $style = if ($bold) { [System.Drawing.FontStyle]::Bold } else { [System.Drawing.FontStyle]::Regular }
    $font = [System.Drawing.Font]::new($fontFamily, $size, $style, [System.Drawing.GraphicsUnit]::Pixel)
    $brush = [System.Drawing.SolidBrush]::new($color)
    $graphics.DrawString($text, $font, $brush, $x, $y)
    $font.Dispose()
    $brush.Dispose()
}

function Paint-Panel($graphics, [int]$x, [int]$y, [int]$width, [int]$height, $fill) {
    $fillBrush = [System.Drawing.SolidBrush]::new($fill)
    $borderPen = [System.Drawing.Pen]::new($line, 1)
    $graphics.FillRectangle($fillBrush, $x, $y, $width, $height)
    $graphics.DrawRectangle($borderPen, $x, $y, $width, $height)
    $fillBrush.Dispose()
    $borderPen.Dispose()
}

function Paint-Bar($graphics, [int]$x, [int]$y, [int]$width, [int]$percent, $color) {
    $backBrush = [System.Drawing.SolidBrush]::new([System.Drawing.ColorTranslator]::FromHtml('#25374D'))
    $fillBrush = [System.Drawing.SolidBrush]::new($color)
    $graphics.FillRectangle($backBrush, $x, $y, $width, 8)
    if ($percent -gt 0) {
        $graphics.FillRectangle($fillBrush, $x, $y, [Math]::Max(2, [int]($width * $percent / 100)), 8)
    }
    $backBrush.Dispose()
    $fillBrush.Dispose()
}

for ($index = 0; $index -lt $scenes.Count; $index++) {
    $scene = $scenes[$index]
    $bitmap = [System.Drawing.Bitmap]::new(1280, 720)
    $graphics = [System.Drawing.Graphics]::FromImage($bitmap)
    $graphics.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::AntiAlias
    $graphics.TextRenderingHint = [System.Drawing.Text.TextRenderingHint]::AntiAliasGridFit
    $graphics.Clear($background)

    $topBrush = [System.Drawing.SolidBrush]::new([System.Drawing.ColorTranslator]::FromHtml('#0B1524'))
    $graphics.FillRectangle($topBrush, 0, 0, 1280, 64)
    $topBrush.Dispose()
    $pen = [System.Drawing.Pen]::new($line, 1)
    $graphics.DrawLine($pen, 0, 63, 1280, 63)
    $graphics.DrawLine($pen, 210, 64, 210, 686)
    $graphics.DrawLine($pen, 0, 686, 1280, 686)
    $pen.Dispose()

    Paint-Text $graphics '哨' 20 14 24 $cyan $true
    Paint-Text $graphics 'Sentinel-X 智哨' 57 18 18 $white $true
    Paint-Text $graphics '实验室 A 区 · 早期异常监测' 254 22 12 $muted
    Paint-Text $graphics '● 控制板在线' 900 23 11 $green
    Paint-Text $graphics '设备 SX-LAB-01' 1034 23 11 $muted
    Paint-Text $graphics '演示模式' 1174 23 11 $amber

    $navItems = @('运行总览', '传感器状态', '主动复核', '事件记录', '设备设置')
    for ($navIndex = 0; $navIndex -lt $navItems.Count; $navIndex++) {
        $navY = 88 + $navIndex * 44
        if ($navIndex -eq 0) {
            $navBrush = [System.Drawing.SolidBrush]::new([System.Drawing.ColorTranslator]::FromHtml('#142B40'))
            $graphics.FillRectangle($navBrush, 14, $navY, 180, 36)
            $navBrush.Dispose()
            Paint-Text $graphics ('▦  ' + $navItems[$navIndex]) 27 ($navY + 9) 13 $cyan $true
        } else {
            Paint-Text $graphics ('◦  ' + $navItems[$navIndex]) 27 ($navY + 9) 13 $muted
        }
    }
    Paint-Text $graphics '设备链路' 24 324 10 ([System.Drawing.ColorTranslator]::FromHtml('#607792'))
    Paint-Text $graphics '● STM32G474 控制板' 24 348 11 $green
    $aiColor = if ($index -eq 5) { $amber } else { $green }
    $aiState = if ($index -eq 5) { '×' } else { '●' }
    Paint-Text $graphics ($aiState + ' RK3588S AI 计算端') 24 375 11 $aiColor
    Paint-Text $graphics '● CAN-FD 通信' 24 402 11 $green
    Paint-Text $graphics '当前策略' 24 451 10 ([System.Drawing.ColorTranslator]::FromHtml('#607792'))
    Paint-Text $graphics 'AI 提议，MCU 校验' 24 476 11 $muted
    Paint-Text $graphics '急停硬件优先' 24 502 11 $muted

    Paint-Text $graphics '运行总览' 236 81 22 $white $true
    Paint-Text $graphics $scene.state 1023 84 15 ([System.Drawing.ColorTranslator]::FromHtml($scene.color)) $true
    Paint-Text $graphics '状态随证据、通信和安全门控变化' 237 110 10 $muted

    $metricX = @(236, 489, 742, 995)
    $metricLabels = @('融合风险', '热阵列最高温', '环境烟雾趋势', 'AI 心跳')
    $metricValues = @($scene.risk + ' / 1000', $scene.temp + ' °C', $scene.smoke + ' %', $scene.heartbeat)
    for ($metricIndex = 0; $metricIndex -lt 4; $metricIndex++) {
        Paint-Panel $graphics $metricX[$metricIndex] 135 238 92 $panel
        Paint-Text $graphics $metricLabels[$metricIndex] ($metricX[$metricIndex] + 15) 148 10 $muted
        Paint-Text $graphics $metricValues[$metricIndex] ($metricX[$metricIndex] + 15) 173 20 $white $true
    }

    Paint-Panel $graphics 236 242 490 273 $panel
    Paint-Text $graphics '现场观察' 253 254 13 $white $true
    Paint-Text $graphics $scene.camera 445 257 10 $muted
    $cameraBrush = [System.Drawing.SolidBrush]::new([System.Drawing.ColorTranslator]::FromHtml('#101B2A'))
    $graphics.FillRectangle($cameraBrush, 252, 282, 458, 188)
    $cameraBrush.Dispose()
    $cameraPen = [System.Drawing.Pen]::new([System.Drawing.ColorTranslator]::FromHtml('#344B64'), 2)
    $graphics.DrawLine($cameraPen, 300, 430, 480, 320)
    $graphics.DrawLine($cameraPen, 480, 320, 665, 430)
    $graphics.DrawRectangle($cameraPen, 300, 366, 365, 104)
    $graphics.DrawRectangle($cameraPen, 350, 405, 250, 30)
    $cameraPen.Dispose()
    $heatColor = if ($index -ge 3 -and $index -le 4) { $red } else { $amber }
    $heatBrush = [System.Drawing.SolidBrush]::new([System.Drawing.Color]::FromArgb(105, $heatColor))
    $graphics.FillEllipse($heatBrush, 492, 346, 70, 70)
    $heatBrush.Dispose()
    $crossPen = [System.Drawing.Pen]::new($cyan, 1)
    if ($index -ge 3 -and $index -le 4) { $crossPen.Color = $red }
    $graphics.DrawRectangle($crossPen, 500, 352, 56, 45)
    $crossPen.Dispose()
    Paint-Text $graphics '本地分析预览 · 画面为界面模拟' 258 481 9 $muted

    Paint-Panel $graphics 742 242 491 128 $panel
    Paint-Text $graphics '多模态证据' 758 254 13 $white $true
    $evidenceLabels = @('视觉火焰', '热异常', '烟雾趋势')
    $evidenceScores = @($scene.vision, $scene.thermal, $scene.smokeScore)
    for ($evidenceIndex = 0; $evidenceIndex -lt 3; $evidenceIndex++) {
        $evidenceY = 285 + $evidenceIndex * 24
        Paint-Text $graphics $evidenceLabels[$evidenceIndex] 760 $evidenceY 10 $muted
        $evidenceColor = if ($evidenceScores[$evidenceIndex] -ge 70) { $red } elseif ($evidenceScores[$evidenceIndex] -ge 35) { $amber } else { $cyan }
        Paint-Bar $graphics 845 ($evidenceY + 5) 260 $evidenceScores[$evidenceIndex] $evidenceColor
        Paint-Text $graphics ($evidenceScores[$evidenceIndex].ToString() + '%') 1120 $evidenceY 10 $white
    }

    Paint-Panel $graphics 742 383 491 132 $panel
    Paint-Text $graphics '事件时间线' 758 395 13 $white $true
    Paint-Text $graphics $scene.event1 760 421 10 $muted
    Paint-Text $graphics $scene.event2 760 447 10 $muted
    Paint-Text $graphics $scene.event3 760 473 10 $muted

    Paint-Panel $graphics 236 530 490 133 $panel
    Paint-Text $graphics '处置流程' 253 543 13 $white $true
    $processItems = @('发现', '复核', '告警', '恢复')
    for ($processIndex = 0; $processIndex -lt 4; $processIndex++) {
        $processX = 267 + $processIndex * 112
        $processColor = if ($index -ge $processIndex + 1) { $green } elseif ($index -eq $processIndex) { $amber } else { $muted }
        Paint-Text $graphics (($processIndex + 1).ToString() + '  ' + $processItems[$processIndex]) $processX 589 11 $processColor
    }
    Paint-Panel $graphics 742 530 491 133 $panel
    Paint-Text $graphics $scene.title 759 544 13 $white $true
    Paint-Text $graphics $scene.desc 759 575 10 $muted
    Paint-Text $graphics '风险建议仍需 MCU 校验 · 急停由硬件直接控制' 759 604 9 $cyan

    $captionBrush = [System.Drawing.SolidBrush]::new([System.Drawing.ColorTranslator]::FromHtml('#07111E'))
    $captionPen = [System.Drawing.Pen]::new($line, 1)
    $graphics.FillRectangle($captionBrush, 234, 671, 998, 35)
    $graphics.DrawRectangle($captionPen, 234, 671, 998, 35)
    $captionBrush.Dispose()
    $captionPen.Dispose()
    Paint-Text $graphics ('场景 ' + ($index + 1) + ' / 7') 247 681 10 $cyan $true
    Paint-Text $graphics $scene.caption 326 680 11 $white
    Paint-Text $graphics '仿真界面 · 非实物测量数据' 1030 680 9 $amber
    Paint-Text $graphics 'Sentinel-X  智哨 · 事件驱动多模态主动巡检' 19 697 9 $muted

    $targetPath = Join-Path $OutputDirectory ('scene-{0:D2}.png' -f $index)
    $bitmap.Save($targetPath, [System.Drawing.Imaging.ImageFormat]::Png)
    $graphics.Dispose()
    $bitmap.Dispose()
}

Write-Output "Rendered $($scenes.Count) interface scenes to $OutputDirectory"
