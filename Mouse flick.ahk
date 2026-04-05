#Requires AutoHotkey v2.0

; --- Config ---
FLICK_DISTANCE := 1200   ; pixels to flick right
FLICK_STEPS := 1    ; smoothness
FLICK_DELAY := 0     ; ms between steps
FLICK_COMEBACK := true  ; whether to flick back left after flicking right
FLICK_COMEBACK_DELAY := 5  ; ms to wait before flicking back

; Sends raw relative mouse movement that games can pick up
SendRawMouseMove(dx, dy) {
    input := Buffer(40, 0)
    NumPut("UInt", 0, input, 0)   ; type = INPUT_MOUSE
    NumPut("Int", dx, input, 8)   ; dx
    NumPut("Int", dy, input, 12)  ; dy
    NumPut("UInt", 0, input, 16)  ; mouseData
    NumPut("UInt", 0x0001, input, 20)  ; dwFlags = MOUSEEVENTF_MOVE
    NumPut("UInt", 0, input, 24)  ; time
    NumPut("UPtr", 0, input, 28)  ; dwExtraInfo
    DllCall("SendInput", "UInt", 1, "Ptr", input.Ptr, "Int", 40)
}

#HotIf WinActive("Roblox")
    XButton2:: {
        global FLICK_DISTANCE, FLICK_STEPS, FLICK_DELAY, FLICK_COMEBACK, FLICK_COMEBACK_DELAY

        stepX := Round(FLICK_DISTANCE / FLICK_STEPS)
        loop FLICK_STEPS {
            SendRawMouseMove(stepX, 0)
            Sleep(FLICK_DELAY)
        }
        if (FLICK_COMEBACK) {
            Sleep(FLICK_COMEBACK_DELAY)
            loop FLICK_STEPS {
                SendRawMouseMove(-stepX, 0)
                Sleep(FLICK_DELAY)
            }
        }
    }
#HotIf