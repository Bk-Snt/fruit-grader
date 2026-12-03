// PLC_PRG - main program, called by MainTask every 10 ms.
// Virtual belt encoder, sequence-number handshake with Python,
// per-lane FIFO tracking, diverter pulses, statistics and Modbus outputs.

// ===== Declaration =====
PROGRAM PLC_PRG
VAR CONSTANT
    CYCLE_S    : LREAL := 0.010;                          // MainTask interval (10 ms)
    BELT_SPEED : LREAL := 150.0;                          // mm/s
    LANE_DIST  : ARRAY[1..3] OF UINT := [250, 450, 650];  // camera to outlet, mm
END_VAR
VAR
    lrBeltPos  : LREAL;
    uiLastSeq  : UINT;
    uiSeq      : UINT;
    uiGrade    : UINT;
    uiCamPos   : UINT;
    uiTarget   : UINT;
    fbLane     : ARRAY[1..3] OF FB_LaneFifo;
    fbPulse    : ARRAY[1..3] OF TP;
    xFire      : BOOL;
    i          : INT;
    uiTotal    : UINT;
    wDiverters : WORD;
    wStatus    : WORD;
END_VAR


// ===== Body =====
// 1. Run / stop / e-stop
IF GVL_IO.xEStop OR GVL_IO.xStop THEN
    GVL_IO.xRunning := FALSE;
ELSIF GVL_IO.xStart THEN
    GVL_IO.xRunning := TRUE;
END_IF
GVL_IO.xFault := GVL_IO.xEStop;

// 2. Reset counters and tracking
IF GVL_IO.xReset THEN
    FOR i := 1 TO 3 DO
        GVL_IO.auiCount[i] := 0;
        fbLane[i].Clear();
    END_FOR
END_IF

// 3. Virtual encoder: belt position in mm
IF GVL_IO.xRunning THEN
    lrBeltPos := lrBeltPos + BELT_SPEED * CYCLE_S;
    IF lrBeltPos >= 65536.0 THEN
        lrBeltPos := lrBeltPos - 65536.0;
    END_IF
END_IF
GVL_IO.uiBeltPos := DINT_TO_UINT(TRUNC(lrBeltPos));

// 4. New apple from Python (sequence-number handshake)
uiSeq    := WORD_TO_UINT(GVL_IO.awHolding[0]);
uiGrade  := WORD_TO_UINT(GVL_IO.awHolding[1]);
uiCamPos := WORD_TO_UINT(GVL_IO.awHolding[2]);
IF uiSeq <> uiLastSeq THEN
    uiLastSeq := uiSeq;
    IF uiGrade >= 1 AND uiGrade <= 3 THEN
        uiTarget := uiCamPos + LANE_DIST[uiGrade];   // wraps at 65536, like the belt
        fbLane[uiGrade].Push(uiTarget);
    END_IF
END_IF

// 5. Fire each diverter when its oldest apple reaches the outlet
wDiverters := 0;
FOR i := 1 TO 3 DO
    xFire := GVL_IO.xRunning AND fbLane[i].Due(GVL_IO.uiBeltPos);
    IF xFire THEN
        fbLane[i].Pop();
        GVL_IO.auiCount[i] := GVL_IO.auiCount[i] + 1;
    END_IF
    fbPulse[i](IN := xFire, PT := T#300MS);
    GVL_IO.axDiverter[i] := fbPulse[i].Q;
    IF fbPulse[i].Q THEN
        wDiverters := wDiverters OR SHL(WORD#1, i - 1);
    END_IF
END_FOR

// 6. Statistics
uiTotal := GVL_IO.auiCount[1] + GVL_IO.auiCount[2] + GVL_IO.auiCount[3];
IF uiTotal > 0 THEN
    GVL_IO.rRejectPct := UINT_TO_REAL(GVL_IO.auiCount[3]) * 100.0 / UINT_TO_REAL(uiTotal);
ELSE
    GVL_IO.rRejectPct := 0.0;
END_IF

// 7. Status and Modbus outputs
wStatus := 0;
IF GVL_IO.xRunning THEN wStatus := wStatus OR WORD#1; END_IF
IF GVL_IO.xFault   THEN wStatus := wStatus OR WORD#2; END_IF

GVL_IO.awInput[0] := UINT_TO_WORD(GVL_IO.uiBeltPos);
GVL_IO.awInput[1] := wDiverters;
GVL_IO.awInput[2] := UINT_TO_WORD(uiLastSeq);
GVL_IO.awInput[3] := wStatus;
GVL_IO.awInput[4] := UINT_TO_WORD(GVL_IO.auiCount[1]);
GVL_IO.awInput[5] := UINT_TO_WORD(GVL_IO.auiCount[2]);
GVL_IO.awInput[6] := UINT_TO_WORD(GVL_IO.auiCount[3]);
