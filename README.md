# Smart Traffic Analysis System

A mathematics-first B.Tech project showing how vectors, matrices, traffic
conservation equations and manual Gaussian Elimination estimate flow through a
small connected road network.

All example inputs are illustrative teaching values, not live traffic data.
Vehicle flows and road-capacity indicators are calculated from the inputs.

## The traffic model

The network contains four intersections (A–D) and eight directed roads. The
editable routing share is the fraction of an intersection's total flow sent
onto one outgoing road. Any unassigned share leaves the modeled network.

Let:

- **b** be the known outside arrivals at A–D, in vehicles/hour.
- **x** be the unknown total flow at each intersection, in vehicles/hour.
- **P** contain routing shares; rows are destinations and columns are origins.

Conservation gives:

```text
x = P x + b
(I - P)x = b
A x = b, where A = I - P
```

The application implements Gaussian Elimination with partial pivoting in
`traffic_math.py`. It records the actual augmented matrix after every row
operation. The application uses NumPy to classify singular systems and verify
matrix calculations; NumPy does not replace the displayed manual elimination.

For each directed road:

```text
road flow = origin intersection flow × route share
capacity utilization = road flow ÷ road capacity × 100%
```

Capacity utilization is not physical density in vehicles per kilometre. The
illustrative status bands are Low (<50%), Moderate (50%–<75%), High (75%–<90%)
and Severe (≥90%).

## Pages

- **Home** introduces the four mathematical ideas and shows the calculated
  network, road flows and a worked intersection equation.
- **Traffic Simulator** offers Normal, Peak Hour and Heavy Traffic presets;
  users can edit four known arrivals, route shares and road capacities.
- **Vector Explorer** displays the external-arrival, intersection-flow and
  road-flow vectors with the values tied to the current inputs.
- **Matrix Explorer** displays the routing matrix and heatmap, demonstrates
  `A + P = I` and `P × x`, and presents a calculated roads-by-scenario flow
  matrix.
- **Linear Equation Solver** constructs each conservation equation and shows
  the coefficient and augmented matrices. It distinguishes inconsistent and
  underdetermined systems.
- **Gaussian Elimination** provides previous/next/reset controls, highlights
  the rows involved in each operation and connects the final solution to the
  road visualization.

The three scenario presets are illustrative:

| Scenario | External demand | Road capacity |
|---|---:|---:|
| Normal | baseline | baseline |
| Peak Hour | +35% | baseline |
| Heavy Traffic | +80% | −15% |

These are deterministic classroom scenarios. They are not forecasts or
measurements.

## Run in VS Code

1. Open this folder in VS Code.
2. Create and activate a virtual environment in PowerShell:

   ```powershell
   py -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

3. Install dependencies:

   ```powershell
   python -m pip install -r requirements.txt
   ```

4. Start the dashboard:

   ```powershell
   streamlit run app.py
   ```

5. Run the tests:

   ```powershell
   python -m unittest discover -s tests -v
   ```

The project uses Python, NumPy, Pandas, Streamlit and Plotly.
