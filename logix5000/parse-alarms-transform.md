# Alarm message transforms

Edit this file to accept, change, or skip suggested transforms. After you finish editing, the selected rules can be added to `parse-alarms.py`.

Source files used for this list:

- `C:\Users\con-Kyran.McGlasson\Downloads\DRWTPPRIPLC001_Alarms.xml`
- `C:\Users\con-Kyran.McGlasson\Downloads\DRWTP_Program.L5X`

Current `_ExtddAlm_` counts: **405** alarms, **334** with a message, **71** blank.

## Shared rules

- Match controller or program tags whose names contain `_ExtddAlm_`.
- Skip a row when it already has an alarm message, unless a one-off correction is listed.
- Skip a row when the tag has no description.
- Default suggested message is: `<prefix> <description>`.
- In suggested messages, expand `EM` to `Equipment Module`.
- Where Alarm Message contains `Cal Override`, replace it with `Calibration Override`.
- Where Alarm Message contains `BW`, replace it with `Backwash`.
- Where Alarm Message contains `LR`, replace it with `Low Rate`.
- Where Alarm Message contains `HR`, replace it with `High Rate`.
- Where Alarm Message contains `SP`, replace it with `Setpoint`.
- In suggested messages, expand `Turb` to `Turbidity`.
- In suggested messages, expand `TWS` to `Treated Water Storage`.
- Where Alarm Message contains `CWS`, replace it with `Clear Water Storage`, except sodium hydroxide tags, which keep `CWS`.
- Where Alarm Message contains `TWS`, replace it with `Treated Water Storage`.
- Every `DRWTP_TLP_EM_0001` alarm message starts with `Treated Water Storage Outlet Sampling`.
- In suggested messages, expand `SRP` to `Supernatant Sampling and Analysis`.
- Where Alarm Message contains `EM Not In Program Mode`, replace it with `Equipment Module Not In Program Mode`.
- Where Alarm Message contains `EM Not Running`, replace it with `Equipment Module Not Running`.
- `DRWTP_WTP_EM_0001_ExtddAlm_05` message: `WTP Main Plant Abnormal Shutdown`.
- `DRWTP_FCO_EM_0001_ExtddAlm_01` message: `Coagulant Water Sampling and Analysis Disabled`.
- Where Alarm Message contains `&amp;`, replace it with `&`.
- Duplicated wording such as `Filter 2 Filter To Waste Time Exceeded` is acceptable.
- `Filter x Filter x Stage 1 & 2 Flocculation Mixer Fault` is reworded to `Filter x Stage 1 & 2 Flocculation Mixer Fault`.
- `Filter x Filter x Shutdown` is reworded to `Filter x Shutdown`.
- `DRWTP_FIL_EM_000x_ExtddAlm_20` message: `Filter x Floated Turbidity Calibration Override`.
- `DRWTP_FIL_EM_000x_ExtddAlm_22` message: `Filter x Filtered Water Turbidity Calibration Override`.
- Where Alarm Message contains `Behanna`, replace it with `Behana`.

## Already implemented

### Transform 1 — Filters

- Apply: yes
- Tag match: `DRWTP_FIL_EM_000x` where `x` is 1 to 6
- Prefix: `Filter x`
- Example: `Filter 2 Filter To Waste Time Exceeded`

### Transform 2 — Filter polymer dosing

- Apply: yes
- Tag match: `DRWTP_GCP_EM_000x` where `x` is 1 to 6
- Prefix: `Filter x Polymer`
- Example: `Filter 4 Polymer Dosing Dilution Water Unexpected Flow Detected`

### One-off correction

- Tag: `DRWTP_GCP_EM_0004_ExtddAlm_05`
- Message: `Filter 4 Polymer Dosing Dilution Water Unexpected Flow Detected`

## Suggested remaining transforms

Change `Apply` to `no` to skip a transform. Change `Prefix` if the wording should be different.

### Transform 3 — UV disinfection

- Apply: yes
- Tag match: `DRWTP_FUV_OU_0001`
- Parent description: `UV Disinfection`
- Prefix: `UV Disinfection`
- Blank alarms: 21
- Example: `UV Disinfection UV1 Dose Low`
- Note: descriptions already include `UV1` to `UV4`.

| Tag | In use | Description | Suggested message |
|---|---|---|---|
| DRWTP_FUV_OU_0001_ExtddAlm_00 | Yes | UV1 Dose Low | UV Disinfection UV1 Dose Low |
| DRWTP_FUV_OU_0001_ExtddAlm_01 | Yes | Shutdown UV1 Dose Low | UV Disinfection Shutdown UV1 Dose Low |
| DRWTP_FUV_OU_0001_ExtddAlm_02 | Yes | UV1 Reactor Flow High | UV Disinfection UV1 Reactor Flow High |
| DRWTP_FUV_OU_0001_ExtddAlm_03 | Yes | UV1 Flow Discrepancy | UV Disinfection UV1 Flow Discrepancy |
| DRWTP_FUV_OU_0001_ExtddAlm_04 | Yes | UV2 Dose Low | UV Disinfection UV2 Dose Low |
| DRWTP_FUV_OU_0001_ExtddAlm_05 | Yes | Shutdown UV2 Dose Low | UV Disinfection Shutdown UV2 Dose Low |
| DRWTP_FUV_OU_0001_ExtddAlm_06 | Yes | UV2 Reactor Flow High | UV Disinfection UV2 Reactor Flow High |
| DRWTP_FUV_OU_0001_ExtddAlm_07 | Yes | UV2 Flow Discrepancy | UV Disinfection UV2 Flow Discrepancy |
| DRWTP_FUV_OU_0001_ExtddAlm_08 | Yes | UV3 Dose Low | UV Disinfection UV3 Dose Low |
| DRWTP_FUV_OU_0001_ExtddAlm_09 | Yes | Shutdown UV3 Dose Low | UV Disinfection Shutdown UV3 Dose Low |
| DRWTP_FUV_OU_0001_ExtddAlm_10 | Yes | UV3 Reactor Flow High | UV Disinfection UV3 Reactor Flow High |
| DRWTP_FUV_OU_0001_ExtddAlm_11 | Yes | UV3 Flow Discrepancy | UV Disinfection UV3 Flow Discrepancy |
| DRWTP_FUV_OU_0001_ExtddAlm_12 | Yes | UV4 Dose Low | UV Disinfection UV4 Dose Low |
| DRWTP_FUV_OU_0001_ExtddAlm_13 | Yes | Shutdown UV4 Dose Low | UV Disinfection Shutdown UV4 Dose Low |
| DRWTP_FUV_OU_0001_ExtddAlm_14 | Yes | UV4 Reactor Flow High | UV Disinfection UV4 Reactor Flow High |
| DRWTP_FUV_OU_0001_ExtddAlm_15 | Yes | UV4 Flow Discrepancy | UV Disinfection UV4 Flow Discrepancy |
| DRWTP_FUV_OU_0001_ExtddAlm_16 | Yes | No UV Reactors Available | UV Disinfection No UV Reactors Available |
| DRWTP_FUV_OU_0001_ExtddAlm_17 | Yes | UV1 Unexpected Flow Detected | UV Disinfection UV1 Unexpected Flow Detected |
| DRWTP_FUV_OU_0001_ExtddAlm_18 | Yes | UV2 Unexpected Flow Detected | UV Disinfection UV2 Unexpected Flow Detected |
| DRWTP_FUV_OU_0001_ExtddAlm_19 | Yes | UV3 Unexpected Flow Detected | UV Disinfection UV3 Unexpected Flow Detected |
| DRWTP_FUV_OU_0001_ExtddAlm_20 | Yes | UV4 Unexpected Flow Detected | UV Disinfection UV4 Unexpected Flow Detected |

### Transform 4 — Backwash

- Apply: yes
- Tag match: `DRWTP_FBW_EM_0001`
- Parent description: `Backwash Equipment Module`
- Prefix: `Backwash`
- Blank alarms: 10
- Example: `Backwash Air Scour Failed`
- Note: some descriptions already start with `Backwash`.

| Tag                           | In use | Description                           | Suggested message                              |
| ----------------------------- | ------ | ------------------------------------- | ---------------------------------------------- |
| DRWTP_FBW_EM_0001_ExtddAlm_00 | Yes    | Washwater Override Enabled            | Backwash Washwater Override Enabled            |
| DRWTP_FBW_EM_0001_ExtddAlm_01 | Yes    | Air Scour Failed                      | Backwash Air Scour Failed                      |
| DRWTP_FBW_EM_0001_ExtddAlm_02 | Yes    | Backwash System Unavailable           | Backwash System Unavailable                    |
| DRWTP_FBW_EM_0001_ExtddAlm_03 | Yes    | 2 or More Filter Backwash Queue Alarm | Backwash 2 or More Filter Backwash Queue Alarm |
| DRWTP_FBW_EM_0001_ExtddAlm_04 | Yes    | Backwash Disabled                     | Backwash Disabled                              |
| DRWTP_FBW_EM_0001_ExtddAlm_05 | Yes    | HR Flow above Temp Target Trigger SP  | Backwash HR Flow above Temp Target Trigger SP  |
| DRWTP_FBW_EM_0001_ExtddAlm_06 | Yes    | Valve 1 Fail to Close                 | Filter Backwash Control Valve 1 Fail to Close  |
| DRWTP_FBW_EM_0001_ExtddAlm_07 | Yes    | Valve 2 Fail to Close                 | Filter Backwash Control Valve 2 Fail to Close  |
| DRWTP_FBW_EM_0001_ExtddAlm_08 | Yes    | Valve 1 Failed to Open                | Filter Backwash Control Valve 1 Failed to Open |
| DRWTP_FBW_EM_0001_ExtddAlm_09 | Yes    | Valve 2 Failed to Open                | Filter Backwash Control Valve 2 Failed to Open |

### Transform 5 — Polymer batching

- Apply: yes
- Tag match: `DRWTP_GCP_OU_0002`
- Parent description: `Powder Polymer Batch Org Unit`
- Prefix: `Polymer Batching`
- Blank alarms: 6
- Example: `Polymer Batching Batching Emergency Stop`

| Tag                           | In use | Description                   | Suggested message                                        |
| ----------------------------- | ------ | ----------------------------- | -------------------------------------------------------- |
| DRWTP_GCP_OU_0002_ExtddAlm_00 | Yes    | Batching System Disabled      | Polymer Batching System Disabled                         |
| DRWTP_GCP_OU_0002_ExtddAlm_01 | Yes    | Batch PLC Comms Failed        | Polymer Batching PLC Comms Failed                        |
| DRWTP_GCP_OU_0002_ExtddAlm_02 | Yes    | Batching Preparation Alarm    | Polymer Batching Preparation Alarm                       |
| DRWTP_GCP_OU_0002_ExtddAlm_03 | Yes    | Powder Hopper Empty Level     | Polymer Batching Powder Hopper Empty Level               |
| DRWTP_GCP_OU_0002_ExtddAlm_04 | Yes    | Batching Emergency Stop       | Polymer Batching Emergency Stop                          |
| DRWTP_GCP_OU_0002_ExtddAlm_05 | Yes    | Prep Water Press Switch Fault | Polymer Batching Preparation Water Pressure Switch Fault |

### Transform 6 — Compressed air

- Apply: yes
- Tag match: `DRWTP_FCA_OU_0001`
- Parent description: `Compressed Air System`
- Prefix: `Compressed Air`
- Blank alarms: 4
- Example: `Compressed Air Compressor 1 Unavailable`
- Note: two descriptions already start with `Compressed Air`.

| Tag                           | In use | Description                    | Suggested message                       |
| ----------------------------- | ------ | ------------------------------ | --------------------------------------- |
| DRWTP_FCA_OU_0001_ExtddAlm_00 | Yes    | Compressor 1 Unavailable       | Compressed Air Compressor 1 Unavailable |
| DRWTP_FCA_OU_0001_ExtddAlm_01 | Yes    | Compressor 2 Unavailable       | Compressed Air Compressor 2 Unavailable |
| DRWTP_FCA_OU_0001_ExtddAlm_02 | Yes    | Compressed Air System Disabled | Compressed Air System Disabled          |
| DRWTP_FCA_OU_0001_ExtddAlm_03 | Yes    | Compressed Air System Fault    | Compressed Air System Fault             |

### Transform 7 — Combined filtered water sampling

- Apply: yes
- Tag match: `DRWTP_FUV_EM_0001`
- Parent description: `Combined Filtered Water Sampling and Analysis Equipment Module`
- Prefix: `Combined Filtered Water Sampling`
- Blank alarms: 4
- Example: `Combined Filtered Water Sampling Equipment Module Not In Program Mode`

| Tag | In use | Description | Suggested message |
|---|---|---|---|
| DRWTP_FUV_EM_0001_ExtddAlm_00 | Yes | EM Not In Program Mode | Combined Filtered Water Sampling Equipment Module Not In Program Mode |
| DRWTP_FUV_EM_0001_ExtddAlm_01 | Yes | Combined Filtered Water Sampling Disabled | Combined Filtered Water Sampling Disabled |
| DRWTP_FUV_EM_0001_ExtddAlm_02 | Yes | Combined Fil Water Turb Cal Override | Combined Filtered Water Sampling Turbidity Calibration Override |
| DRWTP_FUV_EM_0001_ExtddAlm_03 | Yes | Combined Fil Water UVT Cal Override | Combined Filtered Water Sampling UVT Calibration Override |

### Transform 8 — Behana raw water sampling

- Apply: yes
- Tag match: `DRWTP_RWB_EM_0001`
- Parent description: `Behana RW Sampling and Analysis Equipment Module`
- Prefix: `Behana RW Sampling`
- Blank alarms: 4
- Example: `Behana RW Sampling Equipment Module Not In Program Mode`
- Note: existing Behana supply messages that spell the site `Behanna` are corrected to `Behana`. Descriptions on this equipment module already use `Behana`.

| Tag | In use | Description | Suggested message |
|---|---|---|---|
| DRWTP_RWB_EM_0001_ExtddAlm_00 | Yes | EM Not In Program Mode | Behana RW Sampling Equipment Module Not In Program Mode |
| DRWTP_RWB_EM_0001_ExtddAlm_01 | Yes | Behana RW Sampling Disabled | Behana RW Sampling Disabled |
| DRWTP_RWB_EM_0001_ExtddAlm_02 | Yes | Behana RW Turb Cal Override | Behana RW Sampling Turbidity Calibration Override |
| DRWTP_RWB_EM_0001_ExtddAlm_03 | Yes | Behana RW UVT Cal Override | Behana RW Sampling UVT Calibration Override |

### Transform 9 — TWS outlet sampling

- Apply: yes
- Tag match: `DRWTP_TLP_EM_0001`
- Parent description: `TWS Outlet Sampling and Analysis Equipment Module`
- Prefix: `Treated Water Storage Outlet Sampling`
- Blank alarms: 4
- Example: `Treated Water Storage Outlet Sampling QCP pH below Setpoint Alert`
- Note: these four pH alarms are currently **not in use**. Every alarm on this module starts with `Treated Water Storage Outlet Sampling`.
- Note: `DRWTP_TLP_EM_0001_ExtddAlm_06` has a truncated description: `QCP pH above Setpoint Critica`.

| Tag | In use | Description | Suggested message |
|---|---|---|---|
| DRWTP_TLP_EM_0001_ExtddAlm_03 | No | QCP pH below Setpoint Alert | Treated Water Storage Outlet Sampling QCP pH below Setpoint Alert |
| DRWTP_TLP_EM_0001_ExtddAlm_04 | No | QCP pH below Setpoint Critical | Treated Water Storage Outlet Sampling QCP pH below Setpoint Critical |
| DRWTP_TLP_EM_0001_ExtddAlm_05 | No | QCP pH above Setpoint Alert | Treated Water Storage Outlet Sampling QCP pH above Setpoint Alert |
| DRWTP_TLP_EM_0001_ExtddAlm_06 | No | QCP pH above Setpoint Critica | Treated Water Storage Outlet Sampling QCP pH above Setpoint Critica |

### Transform 10 — Mulgrave raw water sampling

- Apply: yes
- Tag match: `DRWTP_RWM_EM_0001`
- Parent description: `Mulgrave RW Sampling and Analysis Equipment Module`
- Prefix: `Mulgrave RW Sampling`
- Blank alarms: 3
- Example: `Mulgrave RW Sampling Equipment Module Not In Program Mode`

| Tag | In use | Description | Suggested message |
|---|---|---|---|
| DRWTP_RWM_EM_0001_ExtddAlm_00 | Yes | EM Not In Program Mode | Mulgrave RW Sampling Equipment Module Not In Program Mode |
| DRWTP_RWM_EM_0001_ExtddAlm_01 | Yes | Mulgrave RW Sampling Disabled | Mulgrave RW Sampling Disabled |
| DRWTP_RWM_EM_0001_ExtddAlm_02 | Yes | Mulgrave RW Turb Cal Override | Mulgrave RW Sampling Turbidity Calibration Override |

### Transform 11 — Supernatant / SRP sampling

- Apply: yes
- Tag match: `DRWTP_SUP_EM_0002`
- Parent description: `Supernatant Sampling and Analysis Equipment Module`
- Prefix: `Supernatant Sampling and Analysis`
- Blank alarms: 3
- Example: `Supernatant Sampling and Analysis Equipment Module Not in Program Mode`
- Note: descriptions already use `SRP Sampling`. Existing supernatant pump messages use `Supernatant Pump Station`.

| Tag | In use | Description | Suggested message |
|---|---|---|---|
| DRWTP_SUP_EM_0002_ExtddAlm_00 | Yes | EM Not in Program Mode | Supernatant Sampling and Analysis Equipment Module Not in Program Mode |
| DRWTP_SUP_EM_0002_ExtddAlm_01 | Yes | SRP Sampling Disabled | Supernatant Sampling and Analysis Disabled |
| DRWTP_SUP_EM_0002_ExtddAlm_02 | Yes | SRP Sampling Cal Override | Supernatant Sampling and Analysis Calibration Override |

### Transform 12 — Clear water storage outlet valves

- Apply: yes
- Tag match: `DRWTP_CWS_EM_0001`
- Parent description: `Clear Water Storage Reservoir & Outlet`
- Prefix: `Clear Water Storage`
- Blank alarms: 2
- Example: `Clear Water Storage Outlet Valve Fail to Close`
- Note: existing messages on this module already use `Clear Water Storage`.

| Tag | In use | Description | Suggested message |
|---|---|---|---|
| DRWTP_CWS_EM_0001_ExtddAlm_02 | Yes | Outlet Valve Fail to Close | Clear Water Storage Outlet Valve Fail to Close |
| DRWTP_CWS_EM_0001_ExtddAlm_03 | Yes | Outlet Valve Fail to Open | Clear Water Storage Outlet Valve Fail to Open |

### Transform 13 — Coagulant unloading

- Apply: yes
- Tag match: `DRWTP_GCA_EM_0003`
- Parent description: `Coagulant Chemical Unloading Bay - Equipment Module`
- Prefix: `Coagulant Unloading`
- Blank alarms: 2
- Example: `Coagulant Unloading Equipment Module Not Running`
- Note: the first description already includes `Coagulant Chemical Unloading Bay`. The matching sodium hydroxide unloading messages use `Sodium Hydroxide Unloading Equipment Module ...`.

| Tag | In use | Description | Suggested message |
|---|---|---|---|
| DRWTP_GCA_EM_0003_ExtddAlm_00 | Yes | Coagulant Chemical Unloading Bay Not In Program Mode | Coagulant Chemical Unloading Bay Equipment Module Not In Program Mode |
| DRWTP_GCA_EM_0003_ExtddAlm_01 | Yes | Equipment Module Not Running | Coagulant Unloading Equipment Module Not Running |

### Transform 14 — Sodium hypochlorite unloading

- Apply: yes
- Tag match: `DRWTP_GCH_EM_0003`
- Parent description: `Sodium Hypochlorite Chemical Unloading Bay - Equipment Module`
- Prefix: `Sodium Hypochlorite Unloading`
- Blank alarms: 2
- Example: `Sodium Hypochlorite Unloading Equipment Module Not Running`
- Note: the first description already includes `Sodium Hypochlorite Unloading`.

| Tag | In use | Description | Suggested message |
|---|---|---|---|
| DRWTP_GCH_EM_0003_ExtddAlm_00 | Yes | Sodium Hypochlorite Unloading Not In Program Mode | Sodium Hypochlorite Unloading Equipment Module Not In Program Mode |
| DRWTP_GCH_EM_0003_ExtddAlm_01 | Yes | Equipment Module Not Running | Sodium Hypochlorite Unloading Equipment Module Not Running |

### Transform 15 — Polymer dosing unit

- Apply: yes
- Tag match: `DRWTP_GCP_OU_0001`
- Parent description: `Powder Polymer L3 Org Unit`
- Prefix: `Polymer Dosing`
- Blank alarms: 2
- Example: `Polymer Dosing System Disabled`

| Tag | In use | Description | Suggested message |
|---|---|---|---|
| DRWTP_GCP_OU_0001_ExtddAlm_00 | Yes | Dosing System Disabled | Polymer Dosing System Disabled |
| DRWTP_GCP_OU_0001_ExtddAlm_01 | Yes | Dosing Too Long in Manual | Polymer Dosing Too Long in Manual |

### Transform 16 — Treated water pumping

- Apply: yes
- Tag match: `DRWTP_TLP_EM_0003`
- Parent description: `Treated Water Pumping and Clear Water Storage - Equipment Module`
- Prefix: `Treated Water Pumping`
- Blank alarms: 2
- Example: `Treated Water Pumping Equipment Module Not In Program Mode`

| Tag | In use | Description | Suggested message |
|---|---|---|---|
| DRWTP_TLP_EM_0003_ExtddAlm_00 | Yes | EM Not In Program Mode | Treated Water Pumping Equipment Module Not In Program Mode |
| DRWTP_TLP_EM_0003_ExtddAlm_01 | Yes | EM Not Running | Treated Water Pumping Equipment Module Not Running |

### Transform 17 — Air scour

- Apply: yes
- Tag match: `DRWTP_FBA_OU_0001`
- Parent description: `Air Scour`
- Prefix: `Air Scour`
- Blank alarms: 1
- Example: `Air Scour No Blowers Available`

| Tag | In use | Description | Suggested message |
|---|---|---|---|
| DRWTP_FBA_OU_0001_ExtddAlm_00 | Yes | No Blowers Available | Air Scour No Blowers Available |

### Transform 18 — Recycle pumps

- Apply: yes
- Tag match: `DRWTP_FRW_OU_0001`
- Parent description: `Recycle Pumps`
- Prefix: `Recycle Pumps`
- Blank alarms: 1
- Example: `No Recycle Pumps Available`

| Tag | In use | Description | Suggested message |
|---|---|---|---|
| DRWTP_FRW_OU_0001_ExtddAlm_00 | Yes | No Recycle Pumps Available | No Recycle Pumps Available |

## Coverage if every suggested transform is applied

- Transforms 3 to 11 would fill 59 of the 71 blank alarms.
- Transforms 3 to 18 would fill all 71 blank alarms.
- Four of those 71 alarms are currently not in use: the Treated Water Storage pH alarms in Transform 9.

## Amendment — CWS and TWS

Found in the 22 Dec 2026 L5X export. Sodium hydroxide alarm messages keep `CWS`.

| Tag | Current alarm message | Updated alarm message |
|---|---|---|
| DRWTP_TLP_EM_0001_ExtddAlm_00 | TWS Outlet Sampling Equipment Module Not In Program Mode | Treated Water Storage Outlet Sampling Equipment Module Not In Program Mode |
| DRWTP_TLP_EM_0001_ExtddAlm_01 | TWS Sampling System Disabled | Treated Water Storage Outlet Sampling System Disabled |
| DRWTP_TLP_EM_0001_ExtddAlm_02 | TWS Sampling System Chlorine Analyser Calibration Override | Treated Water Storage Outlet Sampling System Chlorine Analyser Calibration Override |
| DRWTP_TLP_EM_0002_ExtddAlm_00 | CWS Inlet Sampling Equipment Module Not In Program Mode | Clear Water Storage Inlet Sampling Equipment Module Not In Program Mode |
| DRWTP_TLP_EM_0002_ExtddAlm_01 | CWS Inlet Sampling Disabled | Clear Water Storage Inlet Sampling Disabled |
| DRWTP_TLP_EM_0002_ExtddAlm_02 | CWS Inlet Sampling Chlorine Analyser Calibration Override | Clear Water Storage Inlet Sampling Chlorine Analyser Calibration Override |
| DRWTP_TLP_EM_0002_ExtddAlm_03 | CWS Inlet Sampling pH Analyser Calibration Override | Clear Water Storage Inlet Sampling pH Analyser Calibration Override |
| DRWTP_TLP_EM_0002_ExtddAlm_04 | CWS Inlet Sampling Turbidity Analyser Calibration Override | Clear Water Storage Inlet Sampling Turbidity Analyser Calibration Override |

## Existing style examples

These already-filled messages show the wording used elsewhere in the project:

- `Clear Water Storage EM Not In Program Mode`
- `Treated Water Storage Outlet Sampling Equipment Module Not In Program Mode`
- `Treated Water Storage Outlet Sampling System Disabled`
- `Sodium Hydroxide Unloading Equipment Module Not In Program Mode`
- `Mulgrave Dosed Water Sampling Disabled`
- `Coagulant Dosing EM Not In Program Mode`
- `Sodium Hypochlorite Primary Dosing EM Not In Program Mode`
