#Requires AutoHotkey v2.0

SendMode "Input"
SetKeyDelay 0, 0
ProcessSetPriority "High"

#UseHook
#MaxThreadsPerHotkey 1

global autoClickEnabled := true

; --------- Helpers ---------
ToggleClick() {
    global autoClickEnabled
    autoClickEnabled := !autoClickEnabled
    if !autoClickEnabled
        Send "{LButton up}"
    SoundBeep(autoClickEnabled ? 1500 : 900, 40)
}

; --------- Toggles (Roblox ONLY) ---------
#HotIf WinActive("Roblox")
~RAlt:: ToggleClick()
~/:: ToggleClick()
~Enter:: ToggleClick()
#HotIf

; --------- Auto-click (Roblox ONLY + Enabled ONLY) ---------
#HotIf autoClickEnabled && WinActive("Roblox")
$*LButton:: {
    KeyWait "LButton", "T0.5"
    if !GetKeyState("LButton", "P") || !autoClickEnabled || !WinActive("Roblox")
        return

    while GetKeyState("LButton", "P") && autoClickEnabled && WinActive("Roblox") {
        Send "{LButton down}"
        Sleep 10
        Send "{LButton up}"
        Sleep 40
    }
}
#HotIf
