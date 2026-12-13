import csv
from pathlib import Path

import numpy as np

def int_trap(f, dx, cumulative=False):
    val = 0
    values = [0]
    for i in range(len(f)-1):
        val += (f[i] + f[i+1]) * dx / 2
        if cumulative:
            values.append(val)
    if cumulative:
        return values
    return val

def linear_fit(x, y):
    assert len(x) == len(y) and len(x) > 2
    n = len(x)

    x = np.array(x)
    y = np.array(y)

    m_x = np.mean(x)
    m_y = np.mean(y)
    m_xy = np.mean(x * y)
    m_x2 = np.mean(x * x)

    var = m_x2 - m_x * m_x

    a = (m_xy - m_x * m_y) / var
    b = (m_x2 * m_y - m_x * m_xy) / var

    delta = y - (a * x + b)
    m_delta = np.mean(delta * delta)

    sigma_a = ((m_delta / var) / (n - 2)) ** 0.5
    sigma_b = ((m_delta * m_x2 / var) / (n - 2)) ** 0.5

    return a, sigma_a, b, sigma_b

def read_data(file):
    f = open(file, 'r')

    t = []
    x = []
    v = []
    e = []
    I = []
    F_dist = []
    a = []

    for line in f:
        data = line.split(',')
        t.append(float(data[0]))
        x.append(float(data[1]))
        v.append(float(data[2]))
        e.append(float(data[3]))
        I.append(float(data[4]))
        F_dist.append(float(data[5]))
        a.append(float(data[6]))

    f.close()

    return np.array(t), np.array(x), np.array(v), np.array(e), np.array(I), np.array(F_dist), np.array(a)

def settling_time(t, e, start, tolerance):
    i = len(t) - 1
    while i >= 0 and t[i] >= start and abs(e[i]) <= tolerance:
        i -= 1

    if i == len(t) - 1 or t[-1] - t[i+1] < 2: # at least 2 seconds
        return 'N/R'
    return round(t[i+1] - start, 10)

def find_peaks(t, y, start):
    t_peak = []
    y_peak = []
    for i in range(1, len(t) - 1):
        if t[i] >= start and y[i-1] < y[i] and y[i] >= y[i+1]:
            t_peak.append(t[i])
            y_peak.append(y[i])
    return t_peak, y_peak

def save_data(file, data):
    with open(file, 'w', newline='') as f:
        writer = csv.writer(f)
        for row in data:
            writer.writerow(row)

def save_plot_data(file, data):
    with open(file, 'w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['series', 'x', 'y', 'fit_or_prediction'])
        for name in data:
            x, y = data[name][:2]
            for i in range(len(x)):
                ref = data[name][2][i] if len(data[name]) == 3 else ''
                writer.writerow([name, x[i], y[i], ref])

def stability(sigma):
    if abs(sigma) < 1e-10:
        return 'Marginally stable'
    elif sigma < 0:
        return 'Stable'
    return 'Unstable'

def pd_solution(t, x_r, m, k_p, k_d):
    gamma = k_d / (2 * m)
    omega = (k_p / m - gamma ** 2) ** 0.5
    x = x_r * (1 - np.exp(-gamma * t) * (np.cos(omega * t) + gamma / omega * np.sin(omega * t)))
    return x

def compare(name, quantity, theory, calculated):
    error = abs(calculated - theory)
    relative_error = 100 * error / abs(theory) if theory != 0 else ''
    return [name, quantity, theory, calculated, error, relative_error]

def compare_metrics(info, metrics_header, original, modified):
    data = []
    for i in range(len(metrics_header)):
        if original[i] == '' and modified[i] == '':
            continue

        difference, change, absolute_change = '', '', ''
        if original[i] not in ['', 'N/R'] and modified[i] not in ['', 'N/R']:
            difference = modified[i] - original[i]
            if abs(original[i]) > 1e-10 and metrics_header[i] not in ['mean_error_m', 'MAE_m']:
                change = difference / original[i] * 100
                absolute_change = abs(change)

        data.append(info + [metrics_header[i], original[i], modified[i], difference, change, absolute_change])

    return data




if __name__ == "__main__":
    experiment_dir = Path(__file__).resolve().parent.parent / 'experiments'
    data_dir = Path(__file__).resolve().parent.parent / 'data'

    with open(experiment_dir / 'log.csv', 'r') as f:
        runs = list(csv.DictReader(f))

    scenarios = ['setpoint', 'impulse', 'continuous']
    controllers = ['P', 'PI', 'PD', 'PID']
    gain_values = [
        ('k_p', [5, 10, 20], ['PID_kp5', 'PID', 'PID_kp20']),
        ('k_i', [0.5, 1, 2], ['PID_ki0.5', 'PID', 'PID_ki2']),
        ('k_d', [2.5, 5, 10], ['PID_kd2.5', 'PID', 'PID_kd10'])
    ]

    data = {}
    metrics = {}
    peaks = {}
    growth_rate = {}
    plot_data = {}

    metrics_header = ['IAE_m_s', 'overshoot_percent', 'peak_time_s', 'settling_time_s', 'peak_displacement_m',
                      'recovery_0.5cm_s', 'recovery_1cm_s', 'recovery_2cm_s', 'mean_error_m', 'MAE_m', 'mean_I_m_s',
                      'max_excess_in_window_percent']
    metrics_data = [['name', 'scenario', 'k_p', 'k_i', 'k_d', 'dt_s'] + metrics_header]
    validation = [['name', 'quantity', 'theory', 'calculated', 'absolute_error', 'relative_error_percent']]
    stability_data = [['name', 'dt_s', 'root_1', 'root_2', 'root_3', 'physical_stability', 'Euler_stability',
                       'dt_critical_s', 'sigma_theory', 'sigma_Euler', 'sigma_fit', 'slope_standard_error', 'R_squared']]


    for run in runs:
        name = run['name']
        scenario = run['scenario']
        controller = name.split('_' + scenario + '_dt')[0]
        m = float(run['m'])
        x_r = float(run['x_r'])
        dt = float(run['dt'])
        t_end = float(run['t_end'])
        k_p = float(run['k_p'])
        k_i = float(run['k_i'])
        k_d = float(run['k_d'])
        start = float(run['disturbance_start'])
        end = float(run['disturbance_end'])
        amp = float(run['disturbance_amp'])

        t, x, v, e, I, F_dist, a = read_data(experiment_dir / run['file'])

        key = (controller, scenario, dt)
        if scenario == 'setpoint' or (dt == 0.001 and controller in controllers):
            data[key] = t, x, v, e


        overshoot, peak_time, t_s, max_excess = '', '', '', ''
        peak_displacement, t_r1, t_r2, t_r3 = '', '', '', ''
        mean_error, MAE, mean_I = '', '', ''

        i_start = int(round(start / dt))
        assert np.isclose(t[-1] - t[i_start], 60, rtol=0), name
        if scenario == 'setpoint' and controller in ['PD', 'PID_kp20'] and dt == 0.001:
            IAE_t = int_trap(abs(e[i_start:]), dt, cumulative=True)
            plot_data[f'{controller}_IAE'] = t[i_start:], IAE_t
            IAE = IAE_t[-1]
        else:
            IAE = int_trap(abs(e[i_start:]), dt)

        if scenario == 'setpoint':
            t_s = settling_time(t, e, 0, 0.02 * abs(x_r - x[0]))
            t_peak, x_peak = find_peaks(t, x, 0)
            if len(t_peak) > 0:
                peak_time = t_peak[0]
            max_excess = 100 * max(0, max(x) - x_r) / abs(x_r - x[0])

        elif scenario == 'impulse':
            peak_displacement = max(abs(e[i_start:]))
            t_r1 = settling_time(t, e, end, 0.005)
            t_r2 = settling_time(t, e, end, 0.01)
            t_r3 = settling_time(t, e, end, 0.02)
            if controller == 'PID' and dt == 0.001:
                i = int(round((end + t_r1) / dt))
                plot_data['PID_recovery_0.5cm'] = [t[i]], [x[i]]

        elif scenario == 'continuous':
            i = int(round((t_end - 10) / dt))
            mean_error = int_trap(e[i:], dt) / 10
            MAE = int_trap(abs(e[i:]), dt) / 10
            mean_I = int_trap(I[i:], dt) / 10


        if scenario == 'setpoint':
            if k_i == 0:
                roots = np.roots([m, k_d, k_p])
            else:
                roots = np.roots([m, k_d, k_p, k_i])

            sigma_theory = max(roots.real)
            sigma_Euler = np.log(max(abs(1 + roots * dt))) / dt

            if stability(sigma_theory) == 'Stable' and stability(sigma_Euler) == 'Stable':
                overshoot = max_excess

            dt_critical = ''
            if sigma_theory < -1e-10:
                dt_critical = min(-2 * roots.real / abs(roots) ** 2)
            elif abs(sigma_theory) < 1e-10:
                dt_critical = 0

            if controller == 'PID_ki49.8' and dt == 0.001:
                dt_values = np.linspace(0.000001, 0.0011, 500)
                sigma_values = [np.log(max(abs(1 + roots * step))) / step for step in dt_values]
                plot_data['sigma_Euler'] = dt_values, sigma_values
                plot_data['stability'] = [dt_critical], [sigma_theory]

            slope, sigma_a, r_squared = '', '', ''
            if controller in ['P', 'PI'] or k_i >= 40:
                t_peak, e_peak = find_peaks(t, abs(e), 2)
                e_log = [np.log(err) for err in e_peak]
                slope, sigma_a, b, sigma_b = linear_fit(t_peak, e_log)
                y_fit = [slope * time + b for time in t_peak]

                ss_residual = sum([(e_log[i] - y_fit[i])**2 for i in range(len(t_peak))])
                y_mean = np.mean(e_log)
                ss_total = sum([(e_log[i] - y_mean)**2 for i in range(len(t_peak))])
                r_squared = 1 - ss_residual / ss_total

                peaks[key] = t_peak, e_peak, y_fit
                growth_rate[key] = slope
                validation.append(compare(name, 'Euler growth rate (1/s)', sigma_Euler, slope))

            root3 = roots[2] if k_i != 0 else ''
            stability_data.append([name, dt, roots[0], roots[1], root3, stability(sigma_theory),
                                   stability(sigma_Euler), dt_critical, sigma_theory, sigma_Euler,
                                   slope, sigma_a, r_squared])

        values = [IAE, overshoot, peak_time, t_s, peak_displacement, t_r1, t_r2, t_r3, mean_error, MAE, mean_I, max_excess]
        metrics[key] = values
        metrics_data.append([name, scenario, k_p, k_i, k_d, dt] + values)


        if scenario == 'setpoint' and controller == 'PD':
            gamma = k_d / (2 * m)
            omega = (k_p / m - gamma ** 2) ** 0.5
            x_theory = pd_solution(t, x_r, m, k_p, k_d)
            validation.append(compare(name, 'Peak time (s)', np.pi / omega, peak_time))
            validation.append(compare(name, 'Overshoot (%)', 100 * np.exp(-gamma * np.pi / omega), overshoot))
            validation.append(compare(name, 'Final position (m)', x_r, x[-1]))
            validation.append(compare(name, 'Maximum position error (m)', 0, max(abs(x - x_theory))))

            if dt == 0.001:
                plot_data['PD_theory'] = t, x_theory
            plot_data[f'PD_error_dt{dt}'] = t, x_theory - x

        if scenario == 'continuous' and controller in ['PD', 'PID']:
            e_ss = -amp / k_p if k_i == 0 else 0
            validation.append(compare(name, 'Steady-state error (m)', e_ss, mean_error))
            if k_i != 0:
                validation.append(compare(name, 'Steady-state integral (m s)', -amp / k_i, mean_I))

        if scenario == 'setpoint' and controller == 'P':
            omega = (k_p / m) ** 0.5
            A = (e ** 2 + (v / omega) ** 2) ** 0.5
            ratio = (1 + omega ** 2 * dt ** 2) ** (t / (2 * dt))
            validation.append(compare(name, 'Final amplitude ratio', ratio[-1], A[-1] / A[0]))

            if dt == 0.001:
                plot_data['P_theory'] = t, x_r * (1 - np.cos(omega * t))
            plot_data[f'P_amplitude_dt{dt}'] = t, A / A[0], ratio

    for dt in [0.001, 0.0005]:
        x_P = data['P', 'setpoint', dt][1]
        x_PID = data['PID_ki50', 'setpoint', dt][1]
        validation.append(compare(f'PID_ki50_setpoint_dt{dt}', 'Maximum difference from P (m)', 0, max(abs(x_P - x_PID))))


    sensitivity = [['parameter', 'scenario', 'controller', 'dt_s', 'reference', 'modified',
                    'quantity', 'original_value', 'new_value', 'difference', 'change_percent', 'absolute_change_percent']]

    for scenario in scenarios:
        for dt in [0.001, 0.0005]:
            for parameter, values, names in gain_values:
                for i in [0, 2]:
                    info = [parameter, scenario, names[i], dt, values[1], values[i]]
                    original = metrics['PID', scenario, dt]
                    modified = metrics[names[i], scenario, dt]
                    sensitivity += compare_metrics(info, metrics_header, original, modified)

    for controller, scenario, dt in metrics:
        if dt == 0.001:
            info = ['dt', scenario, controller, dt, dt, dt / 2]
            original = metrics[controller, scenario, dt]
            modified = metrics[controller, scenario, dt / 2]
            sensitivity += compare_metrics(info, metrics_header, original, modified)

    dt = 0.001
    for scenario in scenarios:
        print("IAE over 60 s (m s) -", scenario)
        for controller in controllers:
            print(controller, metrics[controller, scenario, dt][0])
        for step in [dt, dt / 2]:
            IAE = {}
            for controller in controllers:
                IAE[controller] = metrics[controller, scenario, step][0]
            order = sorted(controllers, key=IAE.get)
            print("Increasing IAE for dt =", step, order)
        print()




    for scenario in scenarios:
        for controller in controllers:
            t, x, v, e = data[controller, scenario, dt]
            plot_data[f'{controller}_{scenario}'] = t, x

    t, PD = plot_data['PD_IAE']
    t, PID = plot_data['PID_kp20_IAE']
    for i in range(int(round(20 / dt))+1, len(t)):
        if PID[i-1] <= PD[i-1] and PID[i] > PD[i]:
            plot_data['IAE_cross'] = [t[i]], [PD[i]]
            break

    for parameter, values, names in gain_values:
        for scenario in scenarios:
            IAE = [metrics[name, scenario, dt][0] for name in names]
            relative_deviation = [(val - IAE[1]) / IAE[1] * 100 for val in IAE]
            plot_data[f'{parameter}_{scenario}'] = values, relative_deviation

    for k_i in [40, 50, 60]:
        controller = f'PID_ki{k_i}'
        t, x, v, e = data[controller, 'setpoint', dt]
        t_peak, e_peak, y_fit = peaks[controller, 'setpoint', dt]
        plot_data[f'{controller}_error'] = t, e
        plot_data[f'{controller}_peaks'] = t_peak, e_peak, np.exp(y_fit)

    steps = [0.0001, 0.0005, 0.001]
    sigma_fit = []
    for step in steps:
        t_peak, e_peak, y_fit = peaks['PID_ki49.8', 'setpoint', step]
        plot_data[f'PID_ki49.8_peaks_dt{step}'] = t_peak, e_peak, np.exp(y_fit)
        sigma_fit.append(growth_rate['PID_ki49.8', 'setpoint', step])
    plot_data['sigma_fit'] = steps, sigma_fit

    data_dir.mkdir(parents=True, exist_ok=True)
    save_data(data_dir / 'metrics.csv', metrics_data)
    save_data(data_dir / 'sensitivity.csv', sensitivity)
    save_data(data_dir / 'validation.csv', validation)
    save_data(data_dir / 'stability.csv', stability_data)
    save_plot_data(data_dir / 'plot_data.csv', plot_data)
