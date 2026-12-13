import csv
from datetime import datetime
from pathlib import Path

def run_simulation(args, command):
    x_t = [0] # position (m)
    v_t = [0] # velocity (m/s)
    x_r = args.x_r # target position (m)

    m = args.m # mass (kg)
    t_end = args.t_end # simulation duration (s)
    dt = args.dt # time step (s)

    k_p = args.k_p # PID coefficient: P (N/m)
    k_i = args.k_i # PID coefficient: I (N/(m*s))
    k_d = args.k_d # PID coefficient: D ((N*s)/m)

    I_t = [0] # integral of error (m*s)

    err = lambda x: x_r - x
    accel = lambda x, v, I, dist: (k_p * err(x) + k_i * I - k_d * v + dist) / m

    impulse_start = args.impulse_start # impulse disturbance start time (s)
    impulse_duration = args.impulse_duration # impulse disturbance duration (s)
    impulse_amp = args.impulse_amp # amplitude of impulse disturbance (N)
    impulse = lambda t: 0 if t < impulse_start or t >= impulse_start + impulse_duration else impulse_amp

    continuous_start = args.continuous_start # continuous disturbance start time (s)
    continuous_end = args.continuous_end # continuous disturbance end time (s)
    continuous_amp = args.continuous_amp # amplitude of continuous disturbance (N)
    continuous = lambda t: 0 if t < continuous_start or t >= continuous_end else continuous_amp

    no_disturbance = lambda _: 0

    if args.disturbance == "impulse":
        disturbance = impulse
        start, end, amp = impulse_start, impulse_start + impulse_duration, impulse_amp
    elif args.disturbance == "continuous":
        disturbance = continuous
        start, end, amp = continuous_start, continuous_end, continuous_amp
    else:
        disturbance = no_disturbance
        start, end, amp = 0, 0, 0

    max_steps = int(round(t_end / dt)) # step count

    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    name = args.name or datetime.now().strftime("%Y-%m-%d_%H-%M-%S-%f")
    if Path(name).name != name:
        raise ValueError("Invalid simulation name")

    log = output_dir / ('log.csv' if args.batch else 'manual.csv')
    file_name = f'{name}.txt' if args.batch else f'manual_{name}.txt'
    file = output_dir / file_name

    with open(file, 'w' if args.batch else 'x') as f:
        for cur_step in range(max_steps + 1):
            x_n = x_t[cur_step]
            v_n = v_t[cur_step]
            I_n = I_t[cur_step]

            t_n = cur_step * dt
            dist = disturbance(t_n)
            a = accel(x_n, v_n, I_n, dist)

            new_x = x_n + v_n * dt
            new_v = v_n + a * dt
            new_I = I_n + err(x_n) * dt

            x_t.append(new_x)
            v_t.append(new_v)
            I_t.append(new_I)

            f.write(f"{t_n},{x_n},{v_n},{err(x_n)},{I_n},{dist},{a}\n")

    scenario = "setpoint" if args.disturbance == "none" else args.disturbance
    new_log = not log.exists() or log.stat().st_size == 0

    with open(log, 'a', newline='') as f:
        writer = csv.writer(f)
        if new_log:
            writer.writerow(['name', 'file', 'command', 'scenario', 'm', 'x_0', 'v_0', 'I_0',
                             'x_r', 'k_p', 'k_i', 'k_d', 'dt', 't_end', 'disturbance',
                             'disturbance_start', 'disturbance_end', 'disturbance_amp'])
        writer.writerow([name, file_name, command, scenario, m, x_t[0], v_t[0], I_t[0],
                         x_r, k_p, k_i, k_d, dt, t_end, args.disturbance, start, end, amp])

    if not args.batch:
        print("Data saved to", file)
