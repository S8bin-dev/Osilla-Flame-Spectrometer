const API = {
    connect: () => fetch('/api/connect', { method: 'POST' }).then(async r => {
        if (!r.ok) throw await r.json();
        return r.json();
    }),
    optimize: () => fetch('/api/optimize', { method: 'POST' }).then(r => r.json()),
    baseline: (step) => fetch('/api/baseline', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ step })
    }).then(r => r.json()),
    measure: () => fetch('/api/measure').then(r => r.json()),
    spectrum: () => fetch('/api/spectrum').then(r => r.json()),
    status: () => fetch('/api/status').then(r => r.json())
};

// State
let chart = null;
let liveInterval = null;
let currentModalResolve = null;

// DOM Elements
const els = {
    connectBtn: document.getElementById('btn-connect'),
    optimizeBtn: document.getElementById('btn-optimize'),
    baseBtn: document.getElementById('btn-base'),
    stdBtn: document.getElementById('btn-std'),
    darkBtn: document.getElementById('btn-dark'),
    measureBtn: document.getElementById('btn-measure'),
    liveCheck: document.getElementById('live-mode'),

    steps: {
        setup: document.getElementById('step-setup'),
        cal: document.getElementById('step-calibration'),
        measure: document.getElementById('step-measure')
    },

    status: {
        conn: document.getElementById('status-connection'),
        cal: document.getElementById('status-calibration'),
        exp: document.getElementById('status-exposure')
    },

    result: {
        section: document.getElementById('result-section'),
        val: document.getElementById('res-thickness'),
        mse: document.getElementById('res-mse'),
        peak: document.getElementById('res-peak'),
        warn: document.getElementById('res-warning')
    },

    modal: {
        overlay: document.getElementById('modal-overlay'),
        title: document.getElementById('modal-title'),
        text: document.getElementById('modal-text'),
        ok: document.getElementById('modal-btn-ok'),
        cancel: document.getElementById('modal-btn-cancel')
    }
};

// --- Modal System ---
function showModal(title, text, actionText = "Start Step") {
    return new Promise((resolve) => {
        els.modal.title.innerText = title;
        els.modal.text.innerText = text;
        els.modal.ok.innerText = actionText;
        els.modal.overlay.classList.add('visible');

        currentModalResolve = resolve;
    });
}

function hideModal(result) {
    els.modal.overlay.classList.remove('visible');
    if (currentModalResolve) {
        currentModalResolve(result);
        currentModalResolve = null;
    }
}

els.modal.ok.onclick = () => hideModal(true);
els.modal.cancel.onclick = () => hideModal(false);

// --- Chart ---
function initChart() {
    const ctx = document.getElementById('mainChart').getContext('2d');
    chart = new Chart(ctx, {
        type: 'line',
        data: {
            labels: [],
            datasets: [
                {
                    label: 'Measured',
                    data: [],
                    borderColor: '#2563eb', // Professional Blue
                    backgroundColor: 'rgba(37, 99, 235, 0.05)',
                    borderWidth: 2,
                    pointRadius: 0,
                    tension: 0.1,
                    fill: true
                },
                {
                    label: 'Fit Model',
                    data: [],
                    borderColor: '#dc2626', // Solid Red
                    borderWidth: 2,
                    pointRadius: 0,
                    hidden: true
                }
            ]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            animation: false,
            interaction: { mode: 'index', intersect: false },
            plugins: {
                legend: { labels: { color: '#1e293b', font: { family: 'Inter' } } },
                tooltip: {
                    backgroundColor: 'rgba(255, 255, 255, 0.95)',
                    titleColor: '#0f172a',
                    bodyColor: '#334155',
                    borderColor: '#e2e8f0',
                    borderWidth: 1,
                    padding: 10,
                    displayColors: true
                }
            },
            scales: {
                x: {
                    grid: { color: '#f1f5f9' },
                    ticks: {
                        color: '#64748b',
                        maxTicksLimit: 10
                    },
                    title: { display: true, text: 'Wavelength (nm)', color: '#94a3b8' }
                },
                y: {
                    grid: { color: '#f1f5f9' },
                    ticks: {
                        color: '#64748b',
                        callback: function (value) {
                            if (Math.abs(value) >= 1000) return value.toExponential(1);
                            return value;
                        }
                    },
                    title: { display: true, text: 'Intensity', color: '#94a3b8' },
                    min: 0
                }
            }
        }
    });
}

// --- Workflow Actions ---

async function connect() {
    try {
        els.connectBtn.innerText = "Connecting...";
        await API.connect();

        updateStatus();
        els.connectBtn.innerText = "Connected";
        els.connectBtn.disabled = true;
        els.connectBtn.classList.add('secondary-btn');
        els.connectBtn.classList.remove('primary-btn');

        // STRICT: Only enable Setup (Auto-Exposure)
        els.steps.setup.classList.remove('disabled');
        els.optimizeBtn.classList.add('pulse');

        // Ensure Calibration is disabled
        els.steps.cal.classList.add('disabled');
        els.baseBtn.disabled = true;
        els.stdBtn.disabled = true;
        els.darkBtn.disabled = true;

        startLiveView();

    } catch (e) {
        els.connectBtn.innerText = "Connect Probe";
        alert("Connection Failed: " + (e.detail || e));
    }
}

async function optimize() {
    const confirm = await showModal(
        "Auto-Exposure Setup",
        "Place your STANDARD SILICON WAFER (Brightest Reference) under the probe.",
        "Run Auto-Exposure"
    );

    if (!confirm) return;

    els.optimizeBtn.innerText = "Optimizing...";
    await API.optimize();
    els.optimizeBtn.innerText = "Auto-Exposure Complete";
    els.optimizeBtn.disabled = true;
    els.optimizeBtn.classList.add('secondary-btn');
    els.optimizeBtn.classList.remove('pulse');

    updateStatus();

    // STRICT: Enable Calibration Step and First Button Only
    els.steps.cal.classList.remove('disabled');
    els.baseBtn.disabled = false;
    els.baseBtn.classList.add('pulse');
}

async function captureBaseline(step, btn) {
    let title = "";
    let msg = "";

    if (step === 'base') {
        title = "Step 1: Uncoated Wafer";
        msg = "Place the UNCOATED version of your sample wafer.";
    } else if (step === 'standard') {
        title = "Step 2: Standard Silicon";
        msg = "Place the STANDARD PURE SILICON wafer.";
    } else if (step === 'dark') {
        title = "Step 3: Dark Background";
        msg = "Remove all wafers (or block the probe) to measure dark noise.";
    }

    const confirm = await showModal(title, msg, "Measure");
    if (!confirm) return;

    await API.baseline(step);
    btn.classList.add('done');
    btn.innerText += " ✓";
    btn.disabled = true;
    btn.classList.remove('pulse');

    // STRICT SEQUENCING
    if (step === 'base') {
        els.stdBtn.disabled = false;
        els.stdBtn.classList.add('pulse');
    } else if (step === 'standard') {
        els.darkBtn.disabled = false;
        els.darkBtn.classList.add('pulse');
    } else if (step === 'dark') {
        // All done
        const s = await API.status();
        if (s.calibrated) {
            els.steps.measure.classList.remove('disabled');
            els.status.cal.innerText = "Calibrated";
            els.status.cal.classList.add('connected');

            await showModal(
                "Calibration Complete",
                "System is calibrated and ready to measure samples.",
                "Let's Measure"
            );
        }
    }
}

async function measure() {
    const res = await API.measure();

    // Update Chart
    // Round wavelengths to integers for clean X-axis
    chart.data.labels = res.wavelengths.map(w => Math.round(w));
    chart.data.datasets[0].data = res.reflectance;
    chart.data.datasets[1].data = res.fit_curve;
    chart.data.datasets[1].hidden = false;

    // Update Y-Axis to %
    chart.options.scales.y.title.text = 'Reflectance (%)';
    chart.options.scales.y.min = 0; // Clamp to 0
    chart.update();

    // Update Result
    els.result.section.classList.remove('hidden');
    els.result.val.innerText = res.thickness.toFixed(1) + " nm";
    els.result.mse.innerText = res.mse.toExponential(1);
    els.result.peak.innerText = res.max_counts.toFixed(0);

    if (res.warning) {
        els.result.warn.innerText = "⚠️ " + res.warning;
        els.result.warn.classList.remove('hidden');
    } else {
        els.result.warn.classList.add('hidden');
    }
}

async function updateStatus() {
    const s = await API.status();
    if (s.connected) {
        els.status.conn.innerText = s.mock ? "Connected (Mock)" : "Connected";
        els.status.conn.classList.add('connected');
        els.status.conn.classList.remove('disconnected');
    }
    if (s.integration_time) {
        els.status.exp.innerText = `Exp: ${(s.integration_time / 1000).toFixed(1)} ms`;
    }
}

async function loop() {
    if (!els.liveCheck.checked) return;

    try {
        const data = await API.spectrum();
        chart.data.labels = data.wavelengths.map(w => Math.round(w));
        chart.data.datasets[0].data = data.counts;
        // If measuring reflectance, we might want to switch modes, but for live view raw counts is usually best
        // unless we are in 'measure' mode. For simplicity, live view is always raw counts.
        chart.options.scales.y.title.text = 'Raw Intensity';
        chart.update();
    } catch (e) { }
}

function startLiveView() {
    if (liveInterval) clearInterval(liveInterval);
    liveInterval = setInterval(loop, 200);
}

// Listeners
els.connectBtn.onclick = connect;
els.optimizeBtn.onclick = optimize;

// Enforce Order for Calibration
els.baseBtn.onclick = () => captureBaseline('base', els.baseBtn);
els.stdBtn.onclick = () => captureBaseline('standard', els.stdBtn);
els.darkBtn.onclick = () => captureBaseline('dark', els.darkBtn);

els.measureBtn.onclick = measure;

// Init
initChart();
updateStatus();
