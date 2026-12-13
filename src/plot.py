import csv
from pathlib import Path

import numpy as np
from matplotlib import pyplot as plt





def read_data(file):
    data = {}
    with open(file, 'r', newline='') as f:
        reader = csv.reader(f)
        next(reader)
        for name, x, y, ref in reader:
            if name not in data:
                data[name] = []
            if ref == '':
                data[name].append([float(x), float(y)])
            else:
                data[name].append([float(x), float(y), float(ref)])

    for name in data:
        data[name] = np.array(data[name]).T
    return data


def setpoint(data, figure_dir):
    fig, ((ax1, ax2), (ax3, ax4)) = plt.subplots(2, 2, figsize=(12, 8))

    ax1.set_xlim(0, 60)
    ax1.set_ylim(-275, 340)
    ax1.set_xlabel('Time (s)')
    ax1.set_ylabel('Position (m)')
    ax1.set_title('(a) P and PI')
    ax1.grid(True)
    for controller, color in [('P', 'tab:blue'), ('PI', '#bf5700')]:
        t, x = data[f'{controller}_setpoint']
        ax1.plot(t, x, label=controller, color=color)
    ax1.axhline(10, color='black', linestyle='--', label='Target')
    ax1.legend(loc='upper left', ncol=3)

    ax2.set_xlim(0, 4)
    ax2.set_ylim(-0.5, 12)
    ax2.set_xlabel('Time (s)')
    ax2.set_ylabel('Position (m)')
    ax2.set_title('(b) PD and PID, first 4 s')
    ax2.grid(True)
    for controller, color in [('PD', 'teal'), ('PID', '#ad3157')]:
        t, x = data[f'{controller}_setpoint']
        ax2.plot(t, x, label=controller, color=color, linestyle='-' if controller == 'PD' else '--')
    ax2.axhline(10, color='black', linestyle='--', label='Target')
    ax2.legend(loc='lower right')

    ax3.set_xlim(0, 15)
    ax3.set_ylim(9.75, 10.8)
    ax3.set_xlabel('Time (s)')
    ax3.set_ylabel('Position (m)')
    ax3.set_title('(c) Settling near the target')
    ax3.grid(True)
    for controller, color in [('PD', 'teal'), ('PID', '#ad3157')]:
        t, x = data[f'{controller}_setpoint']
        ax3.plot(t, x, label=controller, color=color, linestyle='-' if controller == 'PD' else '--')
    ax3.axhline(10, color='black', linestyle='--')
    ax3.axhspan(9.8, 10.2, color='gray', alpha=0.2, label='2% tolerance')
    ax3.legend(loc='upper right')

    ax4.set_xlim(0, 60)
    ax4.set_ylim(0, 6.3)
    ax4.set_xlabel('Time (s)')
    ax4.set_ylabel('IAE (m s)')
    ax4.set_title(r'(d) Accumulated error at $h=1$ ms')
    ax4.grid(True)
    t, IAE = data['PD_IAE']
    ax4.plot(t, IAE, color='teal', label=r'PD ($K_P=10$)')
    t, IAE = data['PID_kp20_IAE']
    ax4.plot(t, IAE, '--', color='#76439b', label=r'PID ($K_P=20$)')
    t_cross, IAE_cross = data['IAE_cross'][:, 0]
    ax4.plot(t_cross, IAE_cross, 'ko', markersize=4)
    ax4.annotate(f't = {t_cross:.3f} s', xy=(t_cross, IAE_cross), xytext=(27, 3.6),
                 arrowprops=dict(arrowstyle='->'), backgroundcolor='white')
    ax4.legend(loc='lower right')

    plt.tight_layout(pad=0.8, w_pad=0.8, h_pad=0.8)
    plt.savefig(figure_dir / '1_setpoint.png', dpi=300)

    plt.show()


def disturbance(data, figure_dir):
    fig, ((ax1, ax2), (ax3, ax4)) = plt.subplots(2, 2, figsize=(12, 8))

    plots = [
        (ax1, 'impulse', '(a) Short pulse', 65),
        (ax2, 'continuous', '(b) Sustained force', 65),
        (ax3, 'impulse', '(c) Recovery after the pulse', 15),
        (ax4, 'continuous', '(d) Sustained force', 65)
    ]

    for ax, scenario, title, t_end in plots:
        ax.set_xlim(5, t_end)
        if t_end == 65:
            ax.set_xticks([5, 15, 25, 35, 45, 55, 65])
        ax.set_xlabel('Time (s)')
        ax.set_ylabel('Position (m)')
        ax.set_title(title)
        ax.grid(True)
        ax.axhline(0, color='black', linestyle='--')

        if ax == ax1 or ax == ax2:
            lines = [('P', 'tab:blue'), ('PI', '#bf5700')]
        else:
            lines = [('PD', 'teal'), ('PID', '#ad3157')]

        for controller, color in lines:
            t, x = data[f'{controller}_{scenario}']
            ax.plot(t, x * 100 if ax == ax3 else x, label=controller, color=color,
                    linestyle='--' if controller == 'PID' else '-')
        if ax == ax1 or ax == ax2:
            ax.legend(loc='upper left')

    ax3.set_ylabel('Position (cm)')
    ax3.set_ylim(-3, 15)
    ax3.set_yticks([-3, 0, 3, 6, 9, 12, 15])
    ax3.axvspan(5, 5.1, color='orange', alpha=0.3)
    ax3.axhspan(-1, 1, color='gray', alpha=0.2)
    ax3.set_xticks([5, 7, 9, 11, 13, 15])
    ax3.legend(loc='upper right', ncol=2)

    zoom = ax3.inset_axes([0.38, 0.37, 0.59, 0.40])
    zoom.set_xlim(6.5, 15)
    zoom.set_ylim(-1.25, 0.12)
    zoom.set_xticks([7, 9, 11, 13, 15])
    zoom.set_yticks([-1, -0.5, 0])
    zoom.tick_params(labelsize=13, pad=2)
    zoom.grid(True)
    zoom.axhline(-0.5, color='black', linestyle=':', linewidth=1.5)
    for controller, color in [('PD', 'teal'), ('PID', '#ad3157')]:
        t, x = data[f'{controller}_impulse']
        zoom.plot(t, 100 * x, color=color, linestyle='-' if controller == 'PD' else '--')
    t_recovery, x_recovery = data['PID_recovery_0.5cm'][:, 0]
    zoom.plot(t_recovery, 100 * x_recovery, 'ko', markersize=5)
    zoom.annotate(f'{t_recovery:.3f} s', xy=(t_recovery, 100 * x_recovery), xytext=(9.6, -1.09), fontsize=13,
                  arrowprops=dict(arrowstyle='->'), bbox=dict(facecolor='white', edgecolor='none', pad=1))

    ax4.set_ylim(-0.1, 1.25)
    ax4.legend(loc='upper right', ncol=2)

    plt.tight_layout(pad=0.8, w_pad=0.8, h_pad=0.8)
    plt.savefig(figure_dir / '2_disturbance.png', dpi=300)

    plt.show()


def gain_sensitivity(data, figure_dir):
    fig, axes = plt.subplots(1, 3, figsize=(12, 4.8), sharey=True)
    labels = ['Setpoint', 'Short pulse', 'Sustained force']
    styles = ['o-', 's--', '^-.']
    colors = ['tab:blue', 'teal', '#ad3157']
    titles = ['(a) Proportional gain', '(b) Integral gain', '(c) Derivative gain']

    parameters = ['k_p', 'k_i', 'k_d']
    scenarios = ['setpoint', 'impulse', 'continuous']
    for i in range(3):
        parameter = parameters[i]
        ax = axes[i]
        ax.set_title(titles[i])
        ax.grid(True)
        ax.axhline(0, color='black')

        for j in range(3):
            scenario = scenarios[j]
            values, relative_deviation = data[f'{parameter}_{scenario}']
            ax.plot(values, relative_deviation, styles[j], color=colors[j], label=labels[j], markersize=7)
        ax.set_xticks(values)

    axes[0].set_ylabel('Change in 60 s IAE (%)')
    axes[0].set_xlabel(r'$K_P$ (N/m)')
    axes[1].set_xlabel(r'$K_I$ (N/(m s))')
    axes[2].set_xlabel(r'$K_D$ (N s/m)')
    fig.legend(*axes[0].get_legend_handles_labels(), loc='lower center', ncol=3)

    plt.tight_layout(pad=0.8, rect=(0, 0.12, 1, 1))
    plt.savefig(figure_dir / '3_gain_sensitivity.png', dpi=300)

    plt.show()


def stability(data, figure_dir):
    fig, axes = plt.subplots(2, 2, figsize=(12, 8))
    plots = [(40, 'teal'), (50, 'tab:blue'), (60, '#ad3157')]
    labels = ['(a)', '(b)', '(c)']
    markers = ['o', 's', '^']

    for i in range(3):
        k_i, color = plots[i]
        controller = f'PID_ki{k_i}'
        t, e = data[f'{controller}_error']
        ax = axes.flat[i]
        ax.set_xlim(0, 60)
        ax.set_xlabel('Time (s)')
        ax.set_ylabel('Position error (m)')
        ax.set_title(rf'{labels[i]} $K_I={k_i}$')
        ax.grid(True)
        ax.axhline(0, color='black')
        ax.plot(t, e, color=color)

    ax = axes[1, 1]
    ax.set_xlim(0, 60)
    ax.set_xlabel('Time (s)')
    ax.set_ylabel('Peak absolute error (m)')
    ax.set_title('(d) Peaks and exponential fits')
    ax.grid(True)
    for i in range(3):
        k_i, color = plots[i]
        t_peak, e_peak, e_fit = data[f'PID_ki{k_i}_peaks']
        ax.semilogy(t_peak, e_peak, markers[i], color=color, label=rf'$K_I={k_i}$', markersize=4, fillstyle='none')
        ax.semilogy(t_peak, e_fit, '--', color=color)
    ax.legend(loc='upper left')

    plt.tight_layout(pad=0.8, w_pad=0.8, h_pad=0.8)
    plt.savefig(figure_dir / '4_stability.png', dpi=300)

    plt.show()


def euler_error(data, figure_dir):
    fig, ((ax1, ax2), (ax3, ax4)) = plt.subplots(2, 2, figsize=(12, 8))

    ax1.set_xlim(0, 4)
    ax1.set_xlabel('Time (s)')
    ax1.set_ylabel('Position (m)')
    ax1.set_title('(a) PD control')
    ax1.grid(True)
    t, x_theory = data['PD_theory']
    ax1.plot(t, x_theory, color='tab:blue', linewidth=2)
    t, x = data['PD_setpoint']
    ax1.plot(t, x, '--', color='#ad3157')
    ax1.legend(['Exact', 'Euler (1 ms)'], loc='lower right')

    ax2.set_xlim(0, 4)
    ax2.set_xlabel('Time (s)')
    ax2.set_ylabel('Difference (mm)')
    ax2.set_title(r'(b) PD error, $x_{\mathrm{exact}}-x_{\mathrm{Euler}}$')
    ax2.grid(True)
    for step, style, color in [(0.001, '-', 'tab:blue'), (0.0005, '--', 'teal')]:
        t, error = data[f'PD_error_dt{step}']
        ax2.plot(t, 1000 * error, style, color=color, label=f'{step * 1000:g} ms')
    ax2.legend(loc='upper right')

    ax3.set_xlim(0, 60)
    ax3.set_ylim(-5, 30)
    ax3.set_xlabel('Time (s)')
    ax3.set_ylabel('Position (m)')
    ax3.set_title('(c) P control')
    ax3.grid(True)
    t, x_theory = data['P_theory']
    ax3.plot(t, x_theory, color='tab:blue', linewidth=2)
    t, x = data['P_setpoint']
    ax3.plot(t, x, '--', color='#ad3157')
    ax3.legend(['Exact', 'Euler (1 ms)'], loc='upper left', ncol=2)

    ax4.set_xlim(0, 60)
    ax4.set_yscale('log')
    ax4.set_yticks([1, 1.5, 2, 3, 5, 10, 20], ['1', '1.5', '2', '3', '5', '10', '20'])
    ax4.minorticks_off()
    ax4.set_xlabel('Time (s)')
    ax4.set_ylabel(r'Amplitude ratio $A(t)/A(0)$')
    ax4.set_title('(d) Amplitude in P control')
    ax4.grid(True)
    for step, color in [(0.01, '#ad3157'), (0.001, 'tab:blue'), (0.0005, 'teal')]:
        t, amplitude_ratio, ratio = data[f'P_amplitude_dt{step}']
        ax4.plot(t, amplitude_ratio, color=color, label=f'{step * 1000:g} ms')
        i = int(round(3 / step))
        ax4.plot(t[::i], ratio[::i], 'ko', markersize=3, label='Prediction' if step == 0.0005 else None)
    ax4.legend(loc='upper left')

    plt.tight_layout(pad=0.8, w_pad=0.8, h_pad=0.8)
    plt.savefig(figure_dir / '5_euler_error.png', dpi=300)

    plt.show()


def numerical_stability(data, figure_dir):
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 5))

    ax1.set_xlim(0, 60)
    ax1.set_xlabel('Time (s)')
    ax1.set_ylabel('Peak absolute error (m)')
    ax1.set_title(r'(a) Error peaks at $K_I=49.8$')
    ax1.grid(True)
    for step, marker, color in [(0.001, '^', 'tab:blue'), (0.0005, 's', 'teal'), (0.0001, 'o', '#ad3157')]:
        t_peak, e_peak, e_fit = data[f'PID_ki49.8_peaks_dt{step}']
        ax1.plot(t_peak, e_peak, marker, color=color, label=f'{step * 1000:g} ms', markersize=4, fillstyle='none')
        ax1.plot(t_peak, e_fit, '--', color=color)
    ax1.legend(loc='upper left')

    dt_critical, sigma_theory = data['stability'][:, 0]
    dt_values, sigma_values = data['sigma_Euler']
    steps, sigma_fit = data['sigma_fit']

    ax2.set_xlim(0, 1.1)
    ax2.set_xlabel(r'Time step $h$ (ms)')
    ax2.set_ylabel(r'Growth rate $\sigma$ (1/s)')
    ax2.set_title(r'(b) Growth rate at $K_I=49.8$')
    ax2.grid(True)
    ax2.axhline(0, color='black')
    ax2.plot(dt_values * 1000, sigma_values, label='Euler prediction')
    ax2.axhline(sigma_theory, color='teal', linestyle='--', label='Continuous model')
    ax2.axvline(dt_critical * 1000, color='gray', linestyle=':', label=rf'$h_c={dt_critical*1000:.3f}$ ms')
    ax2.plot(steps * 1000, sigma_fit, 'o', color='#ad3157', label='Simulation')
    ax2.legend(loc='upper left')

    plt.tight_layout(pad=0.8, w_pad=0.8, h_pad=0.8)
    plt.savefig(figure_dir / '6_numerical_stability.png', dpi=300)

    plt.show()





if __name__ == "__main__":
    data_dir = Path(__file__).resolve().parent.parent / 'data'
    figure_dir = Path(__file__).resolve().parent.parent / 'figures'

    plt.rcParams.update({'font.size': 14, 'axes.titlesize': 16, 'legend.fontsize': 13,
                         'legend.handlelength': 1.5, 'legend.columnspacing': 1, 'legend.labelspacing': 0.3,
                         'grid.alpha': 0.45})

    data = read_data(data_dir / 'plot_data.csv')
    figure_dir.mkdir(parents=True, exist_ok=True)
    setpoint(data, figure_dir)
    disturbance(data, figure_dir)
    gain_sensitivity(data, figure_dir)
    stability(data, figure_dir)
    euler_error(data, figure_dir)
    numerical_stability(data, figure_dir)
