// GVL_IO - Global Variable List
// Shared by PLC_PRG, the Modbus TCP server I/O mapping and the HMI.

VAR_GLOBAL
    // Modbus image (mapped on the Modbus device's I/O Mapping tab)
    awHolding   : ARRAY[0..9] OF WORD;   // written by Python
    awInput     : ARRAY[0..9] OF WORD;   // read by Python

    // HMI and machine state
    xStart      : BOOL;                  // Start button (tap)
    xStop       : BOOL;                  // Stop button (tap)
    xReset      : BOOL;                  // Reset counters (tap)
    xEStop      : BOOL;                  // E-stop (toggle)
    xRunning    : BOOL;
    xFault      : BOOL;
    axDiverter  : ARRAY[1..3] OF BOOL;
    auiCount    : ARRAY[1..3] OF UINT;   // Premium, Standard, Reject
    rRejectPct  : REAL;
    uiBeltPos   : UINT;                  // mm, wraps at 65536
END_VAR
