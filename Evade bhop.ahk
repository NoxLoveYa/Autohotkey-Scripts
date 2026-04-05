#Requires AutoHotkey v2.0

SendMode "Input"
SetKeyDelay 0, 0
ProcessSetPriority "High"

#UseHook
#MaxThreadsPerHotkey 1

global bhopEnabled := true

; --------- Helpers ---------
ResetKeys() {
    Send "{Space up}"
    Send "{Ctrl up}"
}

ToggleBhop() {
    global bhopEnabled
    bhopEnabled := !bhopEnabled
    ResetKeys()
    SoundBeep(bhopEnabled ? 1500 : 900, 40)
}

; --------- Toggles (Roblox ONLY) ---------
#HotIf WinActive("Roblox")
~RAlt:: ToggleBhop()
~/:: ToggleBhop()
~Enter:: ToggleBhop()
#HotIf

; --------- Bhop + Auto-crouch (Roblox ONLY + Enabled ONLY) ---------
#HotIf bhopEnabled && WinActive("Roblox")
$*Space:: {
    wasCtrl := GetKeyState("Ctrl", "P")
    if !wasCtrl
        Send "{Ctrl down}"

    try {
        while GetKeyState("Space", "P") && bhopEnabled && WinActive("Roblox") {
            Send "{Space down}"
            Sleep 15
            Send "{Space up}"
            Sleep 45
        }
    } finally {
        if !wasCtrl
            Send "{Ctrl up}"
        Send "{Space up}"
    }
}
#HotIf

; --------- Mouse buttons (Roblox ONLY + passthrough) ---------
#HotIf WinActive("Roblox")
*XButton1:: {
    Send "g"
    Sleep 0
    Send "1"
}

*XButton2:: {
    Send "q"
}
#HotIf