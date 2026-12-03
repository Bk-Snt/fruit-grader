// FB_LaneFifo - ring-buffer FIFO of apples waiting for one outlet.
// Each entry is the belt position (mm) at which that apple reaches the outlet.
// In CODESYS: a Function Block with four methods (Push, Due, Pop, Clear).

// ===== FB_LaneFifo (declaration; body is empty) =====
FUNCTION_BLOCK FB_LaneFifo
VAR CONSTANT
    SIZE      : INT := 16;
END_VAR
VAR
    auiTarget : ARRAY[0..15] OF UINT;   // belt positions where queued apples reach this outlet
    iHead     : INT;
    iTail     : INT;
    iCount    : INT;
END_VAR


// ===== Method Push =====
METHOD Push : BOOL
VAR_INPUT
    uiTarget : UINT;
END_VAR

IF iCount < SIZE THEN
    auiTarget[iTail] := uiTarget;
    iTail  := (iTail + 1) MOD SIZE;
    iCount := iCount + 1;
    Push   := TRUE;                     // FALSE means the queue was full
END_IF


// ===== Method Due =====
METHOD Due : BOOL
VAR_INPUT
    uiBeltPos : UINT;
END_VAR
VAR
    uiDiff : UINT;
END_VAR

IF iCount > 0 THEN
    uiDiff := uiBeltPos - auiTarget[iHead];   // wraps like the 16-bit belt counter
    Due    := uiDiff < 16#8000;                // belt has reached or passed the target
END_IF


// ===== Method Pop =====
METHOD Pop

IF iCount > 0 THEN
    iHead  := (iHead + 1) MOD SIZE;
    iCount := iCount - 1;
END_IF


// ===== Method Clear =====
METHOD Clear

iHead  := 0;
iTail  := 0;
iCount := 0;
