# Commercial Surveillance UAV Sizing App

An interactive Streamlit app for preliminary wing and power sizing of a small commercial surveillance UAV.

## Overview

This project converts the notebook-based sizing workflow into a compact interactive app with:

- grouped inputs for mission requirements and design assumptions
- interactive matching and acceptable-region plots
- live design outputs for wing loading, power loading, wing area, and engine power
- summary tables for governing constraints and derived quantities

## Project Structure

```text
.
|-- app.py
|-- sizing_model.py
|-- requirements.txt
|-- LICENSE
|-- .gitignore
|-- .streamlit/
|   `-- config.toml
`-- Sadraey_Wing_and_Motor_Sizing_SI_Unit_MALE_UAV.ipynb
```

## Quick Start

Install dependencies:

```powershell
pip install -r requirements.txt
```

Run the app:

```powershell
streamlit run app.py
```

## Interface

- `Requirements`: mission-level constraints such as MTOW, speeds, take-off run, climb rate, and operational altitude
- `Assumptions`: aerodynamic, propulsion, and take-off modeling constants
- `Matching Plot`: interactive constraint plot
- `Acceptable Region`: interactive feasible-design plot
- `Constraint Summary`: design-point constraint values and derived quantities

## Notes

- Units are SI throughout.
- The repository includes the source notebook used to derive the current model logic.
- The atmosphere model in `sizing_model.py` uses a compact ISA approximation to keep the app lightweight.

## License

This project is distributed under the MIT License. See [LICENSE](LICENSE).
