import csv
import math
from pathlib import Path

def read_data(file):
    with open(file, 'r') as f:
        return list(csv.DictReader(f))

def value(x, fmt='.7g'):
    if x == '':
        return '-'
    if x == 'N/R':
        return x
    return format(float(x), fmt)

def print_table(header, data, space='  '):
    width = [len(s) for s in header]
    for row in data:
        for i in range(len(row)):
            width[i] = max(width[i], len(row[i]))

    for row in [header] + data:
        line = row[0].ljust(width[0])
        for i in range(1, len(row)):
            line += space + row[i].rjust(width[i])
        print(line)
    print()

def cumulative_IAE(file, dt):
    e = []
    with open(file, 'r') as f:
        for line in f:
            data = line.split(',')
            e.append(abs(float(data[3])))

    val = [0]
    for i in range(len(e)-1):
        val.append(val[-1] + (e[i] + e[i+1]) * dt / 2)
    return val


if __name__ == "__main__":
    experiment_dir = Path(__file__).resolve().parent.parent / 'experiments'
    data_dir = Path(__file__).resolve().parent.parent / 'data'

    scenarios = ['setpoint', 'impulse', 'continuous']
    controllers = ['P', 'PI', 'PD', 'PID']
    steps = [0.001, 0.0005]
    dt = 0.001

    metrics = {}
    for row in read_data(data_dir / 'metrics.csv'):
        metrics[row['name']] = row

    runs = read_data(experiment_dir / 'log.csv')
    cases = set()
    count = {}
    for run in runs:
        cases.add((run['scenario'], run['k_p'], run['k_i'], run['k_d']))
        step = float(run['dt'])
        count[step] = count.get(step, 0) + 1

    print('Simulation conditions')
    run = runs[0]
    print(f"m = {run['m']} kg   x_0 = {run['x_0']} m   v_0 = {run['v_0']} m/s   I_0 = {run['I_0']} m s")
    print(f'Cases = {len(cases)}   Runs = {len(runs)}   Main dt = {dt} s')
    print()
    data = []
    for scenario in scenarios:
        group = [run for run in runs if run['scenario'] == scenario]
        run = group[0]
        start = float(run['disturbance_start'])
        end = float(run['disturbance_end'])
        force = f'[{start:g}, {end:g})' if scenario != 'setpoint' else '-'
        window = f"[{start:g}, {value(run['t_end'])}]"
        data.append([scenario, value(run['x_r']), value(run['disturbance_amp']), force,
                     value(end - start), window, str(len(group))])
    print_table(['Scenario', 'x_r (m)', 'F (N)', 'Force (s)', 'Duration (s)', 'IAE window (s)', 'Runs'], data)

    data = []
    for step in sorted(count, reverse=True):
        data.append([str(step), str(count[step])])
    print_table(['dt (s)', 'Runs'], data)

    print('Controller gains')
    data = []
    for controller in controllers:
        run = metrics[f'{controller}_setpoint_dt{dt}']
        data.append([controller, value(run['k_p']), value(run['k_i']), value(run['k_d'])])
    print_table(['Controller', 'Kp (N/m)', 'Ki (N/(m s))', 'Kd (N s/m)'], data)

    print(f'60 s IAE (m s)   dt = {dt} s')
    data = []
    for controller in controllers:
        row = [controller]
        for scenario in scenarios:
            run = metrics[f'{controller}_{scenario}_dt{dt}']
            row.append(value(run['IAE_m_s'], '.6f'))
        data.append(row)
    print_table(['Controller'] + scenarios, data)

    print('IAE ranking')
    for step in steps:
        for scenario in scenarios:
            IAE = {}
            for controller in controllers:
                IAE[controller] = float(metrics[f'{controller}_{scenario}_dt{step}']['IAE_m_s'])
            order = sorted(controllers, key=IAE.get)
            print(f'dt = {step:<6} s   {scenario:<10}   ' + ' < '.join(order))
    PD = float(metrics[f'PD_continuous_dt{dt}']['IAE_m_s'])
    PID = float(metrics[f'PID_continuous_dt{dt}']['IAE_m_s'])
    print()
    print(f'Continuous force - PID vs PD   dt = {dt} s')
    print(f'IAE change = {(PID - PD) / PD * 100:+.2f}%')
    print()

    sensitivity = {}
    dt_sensitivity = {}
    gain_controllers = []
    for row in read_data(data_dir / 'sensitivity.csv'):
        if row['quantity'] == 'IAE_m_s' and float(row['dt_s']) == dt:
            key = (row['controller'], row['scenario'])
            if row['parameter'] == 'dt':
                dt_sensitivity[key] = row
            else:
                sensitivity[key] = row
                if row['scenario'] == 'setpoint':
                    gain_controllers.append(row['controller'])

    print('Setpoint response (2% band, 2 s)')
    data = []
    for controller in controllers + gain_controllers:
        run = metrics[f'{controller}_setpoint_dt{dt}']
        data.append([controller, value(run['IAE_m_s'], '.6f'), value(run['overshoot_percent']), value(run['peak_time_s']),
                     value(run['settling_time_s']), value(run['max_excess_in_window_percent'])])
    print_table(['Controller', 'IAE (m s)', 'Overshoot (%)', 'Peak (s)', 'Settling (s)', 'Max excess (%)'], data)

    print(f'Setpoint response - first entry and settling (2% band, dt = {dt} s)')
    data = []
    for run in runs:
        name = run['name']
        controller = name.split('_setpoint')[0]
        if run['scenario'] == 'setpoint' and float(run['dt']) == dt and controller in controllers + gain_controllers:
            tolerance = 0.02 * abs(float(run['x_r']) - float(run['x_0']))
            first = 'N/R'
            with open(experiment_dir / run['file'], 'r') as f:
                for line in f:
                    row = line.split(',')
                    if first == 'N/R' and abs(float(row[3])) <= tolerance:
                        first = float(row[0])
                    if float(row[3]) <= 0:
                        break
            data.append([controller, value(first), value(row[0]), value(row[2]), value(float(run['k_i']) * float(row[4])),
                         value(metrics[name]['settling_time_s'])])
    print_table(['Controller', 'First entry (s)', 'First x >= target (s)', 'v then (m/s)', 'Ki I then (N)', 'Settling (s)'], data)

    print('Impulse response - recovery time from pulse end')
    data = []
    for controller in controllers + gain_controllers:
        run = metrics[f'{controller}_impulse_dt{dt}']
        data.append([controller, value(run['IAE_m_s'], '.6f'), value(run['peak_displacement_m']), value(run['recovery_0.5cm_s']),
                     value(run['recovery_1cm_s']), value(run['recovery_2cm_s'])])
    print_table(['Controller', 'IAE (m s)', 'Max |x| (m)', '0.5 cm (s)', '1 cm (s)', '2 cm (s)'], data)

    print(f'Impulse response - motion after pulse end (dt = {dt} s)')
    data = []
    for run in runs:
        controller = run['name'].split('_impulse')[0]
        if run['scenario'] == 'impulse' and float(run['dt']) == dt and controller in controllers:
            end = float(run['disturbance_end'])
            t, x, I = [], [], []
            with open(experiment_dir / run['file'], 'r') as f:
                for line in f:
                    row = line.split(',')
                    if float(row[0]) >= end:
                        t.append(float(row[0]))
                        x.append(float(row[1]))
                        I.append(float(row[4]))

            for i in range(len(x)):
                if x[i] < 0:
                    break
            j = x.index(max(x, key=abs))
            data.append([controller, value(t[j]), value(t[i]), value(float(run['k_i']) * I[i], 'z.6f'), value(min(x) * 100)])
    print_table(['Controller', 't at max |x| (s)', 'First t with x < 0 (s)', 'Ki I then (N)', 'Min x (cm)'], data)

    print('Continuous force - 60 s IAE and averages over 55-65 s')
    data = []
    for controller in controllers + gain_controllers:
        run = metrics[f'{controller}_continuous_dt{dt}']
        data.append([controller, value(run['IAE_m_s'], '.6f'), value(run['mean_error_m']), value(run['MAE_m']),
                     value(run['mean_I_m_s'])])
    print_table(['Controller', 'IAE (m s)', 'Mean e (m)', 'MAE (m)', 'Mean I (m s)'], data)

    print(f'PID gain sensitivity - 60 s IAE (m s) vs PID (10, 1, 5)   dt = {dt} s')
    data = [['PID']]
    for scenario in scenarios:
        data[0].append(value(metrics[f'PID_{scenario}_dt{dt}']['IAE_m_s'], '.6f'))
    for controller in gain_controllers:
        row = [controller]
        for s in scenarios:
            run = sensitivity[controller, s]
            IAE = float(run['new_value'])
            change = float(run['change_percent'])
            row.append(f'{IAE:.6f} ({change:+.3f}%)')
        data.append(row)
    print_table(['Controller'] + scenarios, data)

    print('Cumulative setpoint IAE (m s) - PD vs PID (Kp = 20)')
    data = []
    for step in steps:
        PD = cumulative_IAE(experiment_dir / f'PD_setpoint_dt{step}.txt', step)
        PID = cumulative_IAE(experiment_dir / f'PID_kp20_setpoint_dt{step}.txt', step)
        j = round(20 / step)
        cross = 'N/R'
        for i in range(j+1, len(PD)):
            if PID[i-1] <= PD[i-1] and PID[i] > PD[i]:
                cross = value(i * step)
                break
        data.append([str(step), value(PD[j]), value(PID[j]), value(PD[-1]), value(PID[-1]), cross])
    print_table(['dt (s)', 'PD 20s', 'PID 20s', 'PD 60s', 'PID 60s', 'Cross (s)'], data)

    print('Setpoint stability')
    stability = read_data(data_dir / 'stability.csv')
    data = []
    rates = []
    for row in stability:
        name = row['name']
        controller = name.split('_setpoint_dt')[0]
        physical = row['physical_stability'].replace('Marginally stable', 'Marginal')
        data.append([controller, row['dt_s'], physical, row['Euler_stability'],
                     value(row['dt_critical_s'], '.9g'), value(metrics[name]['settling_time_s'])])

        if row['sigma_fit'] != '':
            sigma = 0 if physical == 'Marginal' else float(row['sigma_theory'])
            rates.append([controller, row['dt_s'], value(sigma, '.7f'),
                          value(row['sigma_Euler'], '.10f'), value(row['sigma_fit'], '.10f'),
                          value(row['slope_standard_error'], '.2e'), value(row['R_squared'], '.12f')])
    print_table(['Controller', 'dt (s)', 'Physical', 'Euler', 'Critical dt (s)', 'Settling (s)'], data)
    print('Amplitude growth rate (1/s)')
    print_table(['Controller', 'dt(s)', 'Physical', 'Euler', 'Fit', 'SE(Fit)', 'R^2'], rates, ' ')
    for row in stability:
        if row['name'] == 'PID_kp20_setpoint_dt0.001':
            sigma = float(row['sigma_theory'])
            print(f'PID (Kp = 20)   Re(s_max) = {sigma:.8f} /s   time constant = {-1 / sigma:.2f} s')
            print()

    print('PID (Ki = 49.8) - growth rate relative to the continuous model')
    data = []
    for row in stability:
        if row['name'].startswith('PID_ki49.8_setpoint'):
            sigma = float(row['sigma_theory'])
            fit = float(row['sigma_fit'])
            error = abs(fit - sigma) / abs(sigma) * 100
            data.append([value(1000 * float(row['dt_s'])), value(sigma, '.8f'),
                         value(fit, '+.8f'), value(error, '.2f')])
    print_table(['dt (ms)', 'Model (1/s)', 'Fit (1/s)', 'Rel. err. (%)'], data)

    print('IAE change (%)   dt = 0.001 s -> 0.0005 s')
    data = []
    for controller in controllers:
        row = [controller]
        for scenario in scenarios:
            run = dt_sensitivity[controller, scenario]
            row.append(value(run['change_percent'], '+.6f'))
        data.append(row)
    print_table(['Controller'] + scenarios, data)

    print('Theory vs simulation')
    labels = {
        'Final amplitude ratio': 'Euler A(60)/A(0)',
        'Final position (m)': 'x(60) (m)',
        'Maximum position error (m)': 'max |x-x_th| (m)',
        'Steady-state error (m)': 'Mean e (m)',
        'Steady-state integral (m s)': 'Mean I (m s)',
        'Maximum difference from P (m)': 'max|x-xP| (m)'
    }
    error = {}
    data = []
    for row in read_data(data_dir / 'validation.csv'):
        if row['quantity'] == 'Euler growth rate (1/s)':
            continue
        run = metrics[row['name']]
        controller = row['name'].split('_' + run['scenario'] + '_dt')[0]
        if row['quantity'] == 'Maximum position error (m)':
            error[float(run['dt_s'])] = float(row['calculated'])
        label = labels.get(row['quantity'], row['quantity'])
        data.append([controller + ' ' + label, run['dt_s'], value(row['theory'], '.9g'),
                     value(row['calculated'], '.9g'), value(row['absolute_error'], '.4g'),
                     value(row['relative_error_percent'], '.4g')])
    print_table(['Quantity', 'dt (s)', 'Theory', 'Calculated', 'Abs. err.', 'Rel. (%)'], data)
    p = math.log2(error[0.001] / error[0.0005])
    print(f'PD convergence order = {p:.5f}')
