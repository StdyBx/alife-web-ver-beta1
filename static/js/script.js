document.addEventListener('DOMContentLoaded', () => {
    // --- DOM Elements ---
    const langToggle = document.getElementById('langToggle');
    const canvas = document.getElementById('simulationCanvas');
    const ctx = canvas.getContext('2d');
    const chartCanvas = document.getElementById('populationChart');
    const startBtn = document.getElementById('startBtn');
    const pauseBtn = document.getElementById('pauseBtn');
    const speedSlider = document.getElementById('speed');
    const speedValSpan = document.getElementById('speed_val');
    const paramContainer = document.getElementById('param-container');
    const downloadPopCsvBtn = document.getElementById('downloadPopCsvBtn');
    const downloadDistCsvBtn = document.getElementById('downloadDistCsvBtn');

    // --- Simulation State ---
    let isRunning = false;
    let timeoutId;
    let populationChart;
    let maxEnergy = 200;

    // --- Config ---
    const gridConfig = { grid_width: 80, grid_height: 60 };
    canvas.width = 1200;
    canvas.height = 900;
    const cellWidth = canvas.width / gridConfig.grid_width;
    const cellHeight = canvas.height / gridConfig.grid_height;
    const colors = { herbivore: '#44aaff', carnivore: '#ff5544', plant: '#55cc55' };

    // --- Translations ---
    const translations = {
        en: {
            title: "Artificial Life Simulation",
            controls_title: "Controls",
            start_btn: "Start / Reset",
            pause_btn: "Pause / Resume",
            speed_label: "Speed: {val} FPS",
            data_export_title: "Data Export",
            download_pop_csv_btn: "Download Population (CSV)",
            download_dist_csv_btn: "Download Distribution (CSV)",
            stats_title: "Statistics",
            stat_step_label: "Step",
            stat_herb_label: "Herbivores",
            stat_carn_label: "Carnivores",
            stat_plant_label: "Plants",
            legend_title: "Legend",
            legend_herb: "Herbivore (Circle)",
            legend_carn: "Carnivore (Circle)",
            legend_plant: "Plant (Square)",
            legend_note: "Note: Animal opacity indicates energy level (brighter = higher energy).",
            params_title: "Parameters",
            param_cat_env: "Environment",
            param_cat_beh: "Behavior",
            param_cat_ai: "Intelligence (AI)",
            init_herbivores: "Initial Herbivores",
            init_carnivores: "Initial Carnivores",
            plant_regrow_time: "Plant Regrow Time (steps)",
            initial_energy: "Initial Energy",
            energy_decay_rate: "Energy Decay Rate",
            move_energy_cost: "Move Energy Cost",
            herbivore_energy_gain: "Herbivore Energy Gain",
            carnivore_energy_gain: "Carnivore Energy Gain",
            reproduce_energy_req: "Reproduce Energy Req.",
            reproduce_energy_cost: "Reproduce Energy Cost",
            herbivore_use_ai: "Herbivore AI",
            carnivore_use_ai: "Carnivore AI",
            observation_radius: "Observation Radius",
            mutation_rate: "Mutation Rate (%)",
            learning_rate: "Learning Rate",
            discount_factor: "Discount Factor",
            exploration_rate: "Exploration Rate",
            chart_herb_label: "Herbivores",
            chart_carn_label: "Carnivores",
            extinction_alert: "Simulation ended: All animals have gone extinct.",
        },
        ja: {
            title: "人工生命シミュレーション",
            controls_title: "操作",
            start_btn: "開始 / リセット",
            pause_btn: "一時停止 / 再開",
            speed_label: "速度: {val} FPS",
            data_export_title: "データ出力",
            download_pop_csv_btn: "個体数データをダウンロード (CSV)",
            download_dist_csv_btn: "分布データをダウンロード (CSV)",
            stats_title: "統計",
            stat_step_label: "ステップ",
            stat_herb_label: "草食動物",
            stat_carn_label: "肉食動物",
            stat_plant_label: "植物",
            legend_title: "凡例",
            legend_herb: "草食動物 (円)",
            legend_carn: "肉食動物 (円)",
            legend_plant: "植物 (四角)",
            legend_note: "補足: 動物の不透明度はエネルギー量を表します（明るいほど高エネルギー）。",
            params_title: "パラメータ",
            param_cat_env: "環境",
            param_cat_beh: "行動",
            param_cat_ai: "知能 (AI)",
            init_herbivores: "草食動物の初期数",
            init_carnivores: "肉食動物の初期数",
            plant_regrow_time: "植物の再生時間 (ステップ)",
            initial_energy: "初期エネルギー",
            energy_decay_rate: "エネルギー自然減衰率",
            move_energy_cost: "移動エネルギーコスト",
            herbivore_energy_gain: "草食動物のエネルギー回復量",
            carnivore_energy_gain: "肉食動物のエネルギー回復量",
            reproduce_energy_req: "繁殖に必要なエネルギー",
            reproduce_energy_cost: "繁殖のエネルギーコスト",
            herbivore_use_ai: "草食動物のAI",
            carnivore_use_ai: "肉食動物のAI",
            observation_radius: "観測範囲",
            mutation_rate: "突然変異率 (%)",
            learning_rate: "学習率",
            discount_factor: "割引率",
            exploration_rate: "探索率",
            chart_herb_label: "草食動物",
            chart_carn_label: "肉食動物",
            extinction_alert: "シミュレーション終了: 全ての動物が絶滅しました。",
        }
    };

    // --- Parameter Definitions ---
    const parameterDefinitions = {
        'param_cat_env': {
            'init_herbivores': { type: 'range', min: 1, max: 200, value: 50, step: 1 },
            'init_carnivores': { type: 'range', min: 0, max: 50, value: 5, step: 1 },
            'plant_regrow_time': { type: 'range', min: 1, max: 100, value: 15, step: 1 },
            'initial_energy': { type: 'range', min: 50, max: 300, value: 150, step: 10 },
        },
        'param_cat_beh': {
            'energy_decay_rate': { type: 'range', min: 0.1, max: 5, value: 0.5, step: 0.1 },
            'move_energy_cost': { type: 'range', min: 0, max: 5, value: 1, step: 0.1 },
            'herbivore_energy_gain': { type: 'range', min: 10, max: 200, value: 70, step: 5 },
            'carnivore_energy_gain': { type: 'range', min: 10, max: 300, value: 150, step: 10 },
            'reproduce_energy_req': { type: 'range', min: 100, max: 500, value: 200, step: 10 },
            'reproduce_energy_cost': { type: 'range', min: 25, max: 250, value: 75, step: 5 },
        },
        'param_cat_ai': {
            'herbivore_use_ai': { type: 'checkbox', checked: true },
            'carnivore_use_ai': { type: 'checkbox', checked: true },
            'observation_radius': { type: 'range', min: 1, max: 10, value: 3, step: 1 },
            'mutation_rate': { type: 'range', min: 0, max: 20, value: 5, step: 0.5 },
            'learning_rate': { type: 'range', min: 0.01, max: 1, value: 0.1, step: 0.01 },
            'discount_factor': { type: 'range', min: 0.1, max: 1, value: 0.9, step: 0.05 },
            'exploration_rate': { type: 'range', min: 0.01, max: 1, value: 0.1, step: 0.01 },
        }
    };

    // --- Functions ---
    function setLanguage(lang) {
        document.body.classList.toggle('lang-ja', lang === 'ja');
        const dict = translations[lang];
        document.querySelectorAll('[data-lang-key]').forEach(el => {
            const key = el.dataset.langKey;
            if (dict[key]) {
                if (key === 'speed_label') {
                    el.innerHTML = dict[key].replace('{val}', `<span id="speed_val">${speedSlider.value}</span>`);
                } else {
                    // --- バグ修正: ラベルのテキスト部分のみを更新 ---
                    // ラベル内のテキストを持つspanを特定して更新する
                    const textNode = el.querySelector('.param-label-text');
                    if (textNode) {
                        textNode.textContent = dict[key];
                    } else {
                        el.textContent = dict[key];
                    }
                    // --- 修正ここまで ---
                }
            }
        });
        if(populationChart) {
            populationChart.data.datasets[0].label = dict.chart_herb_label;
            populationChart.data.datasets[1].label = dict.chart_carn_label;
            populationChart.update('none');
        }
    }

    function createParamUI() {
        for (const categoryKey in parameterDefinitions) {
            const fieldset = document.createElement('fieldset');
            const legend = document.createElement('legend');
            legend.dataset.langKey = categoryKey;
            fieldset.appendChild(legend);

            for (const key in parameterDefinitions[categoryKey]) {
                const param = parameterDefinitions[categoryKey][key];
                const div = document.createElement('div');
                const label = document.createElement('label');
                label.htmlFor = key;

                if (param.type === 'range') {
                    // --- バグ修正: ラベルの構造を改善 ---
                    const labelTextSpan = document.createElement('span');
                    labelTextSpan.className = 'param-label-text';
                    labelTextSpan.dataset.langKey = key; // 翻訳用のキーを設定

                    const valueSpan = document.createElement('span');
                    valueSpan.id = `${key}_val`;
                    valueSpan.textContent = param.value;
                    
                    label.appendChild(labelTextSpan);
                    label.appendChild(document.createTextNode(": "));
                    label.appendChild(valueSpan);
                    // --- 修正ここまで ---

                    const input = document.createElement('input');
                    input.type = 'range'; input.id = key; input.min = param.min;
                    input.max = param.max; input.value = param.value; input.step = param.step;
                    input.addEventListener('input', () => valueSpan.textContent = input.value);
                    div.appendChild(label);
                    div.appendChild(input);
                } else if (param.type === 'checkbox') {
                    const input = document.createElement('input');
                    input.type = 'checkbox'; input.id = key; input.checked = param.checked;
                    label.dataset.langKey = key; // 翻訳用のキーを設定
                    div.classList.add('param-item');
                    div.appendChild(input);
                    div.appendChild(label);
                }
                fieldset.appendChild(div);
            }
            paramContainer.appendChild(fieldset);
        }
    }

    function collectConfig() {
        const config = { ...gridConfig };
        for (const category in parameterDefinitions) {
            for (const key in parameterDefinitions[category]) {
                const input = document.getElementById(key);
                config[key] = (input.type === 'checkbox') ? input.checked : input.value;
            }
        }
        return config;
    }

    async function startSimulation() {
        if (isRunning) {
            isRunning = false;
            clearTimeout(timeoutId);
        }
        const simConfig = collectConfig();
        try {
            const response = await fetch('/start', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(simConfig),
            });
            if (!response.ok) {
                const errorData = await response.json().catch(() => ({'error': 'Server returned a non-JSON error response.'}));
                throw new Error(`Initialization failed: ${errorData.error || response.statusText}`);
            }
            initChart();
            isRunning = true;
            const lang = langToggle.checked ? 'ja' : 'en';
            startBtn.textContent = translations[lang].start_btn;
            pauseBtn.disabled = false;
            downloadPopCsvBtn.disabled = false;
            downloadDistCsvBtn.disabled = false;
            pauseBtn.textContent = translations[lang].pause_btn.split(' / ')[0];
            gameLoop();
        } catch (error) {
            console.error('Error starting simulation:', error);
            alert(`Could not start simulation:\n${error.message}\n\n(Check browser console for more details)`);
        }
    }

    function gameLoop() {
        if (!isRunning) return;

        fetch('/step')
            .then(response => response.ok ? response.json() : response.json().then(err => Promise.reject(err)))
            .then(data => {
                if (data.error) throw new Error(data.error);
                
                maxEnergy = data.max_energy;
                drawWorld(data);
                updateStats(data.stats);
                updateChart(data.history);

                if (data.simulation_over) {
                    isRunning = false;
                    const lang = langToggle.checked ? 'ja' : 'en';
                    alert(translations[lang].extinction_alert);
                    pauseBtn.disabled = true;
                    pauseBtn.textContent = translations[lang].pause_btn.split(' / ')[1];
                    return;
                }

                const speed = speedSlider.value;
                const delay = 1000 / speed;
                timeoutId = setTimeout(gameLoop, delay);
            })
            .catch(error => {
                console.error('Error during simulation step:', error);
                alert(`An error occurred during the simulation:\n${error.error || error.message}`);
                isRunning = false;
                const lang = langToggle.checked ? 'ja' : 'en';
                pauseBtn.textContent = translations[lang].pause_btn.split(' / ')[1];
                pauseBtn.disabled = true;
            });
    }

    function drawWorld(data) {
        ctx.clearRect(0, 0, canvas.width, canvas.height);
        ctx.fillStyle = colors.plant;
        data.plants.forEach(([x, y]) => {
            ctx.fillRect(x * cellWidth, y * cellHeight, cellWidth, cellHeight);
        });

        data.animals.forEach(animal => {
            ctx.globalAlpha = 0.3 + 0.7 * (animal.energy / maxEnergy);
            ctx.fillStyle = (animal.species === 'Herbivore') ? colors.herbivore : colors.carnivore;
            const radius = cellWidth / 2;
            ctx.beginPath();
            ctx.arc(animal.x * cellWidth + radius, animal.y * cellHeight + radius, radius, 0, 2 * Math.PI);
            ctx.fill();
        });
        ctx.globalAlpha = 1.0;
    }

    function updateStats(stats) {
        document.getElementById('stat_step').textContent = stats.step;
        document.getElementById('stat_herbivores').textContent = stats.herbivores;
        document.getElementById('stat_carnivores').textContent = stats.carnivores;
        document.getElementById('stat_plants').textContent = stats.plants;
    }
    
    function initChart() {
        if (populationChart) populationChart.destroy();
        const chartCtx = chartCanvas.getContext('2d');
        const lang = langToggle.checked ? 'ja' : 'en';
        populationChart = new Chart(chartCtx, {
            type: 'line',
            data: {
                labels: [],
                datasets: [
                    { label: translations[lang].chart_herb_label, data: [], borderColor: colors.herbivore, tension: 0.1, fill: false, pointRadius: 0 },
                    { label: translations[lang].chart_carn_label, data: [], borderColor: colors.carnivore, tension: 0.1, fill: false, pointRadius: 0 }
                ]
            },
            options: {
                responsive: true, maintainAspectRatio: false,
                scales: {
                    x: { ticks: { color: '#9e9e9e' }, grid: { color: '#444' } },
                    y: { ticks: { color: '#9e9e9e' }, grid: { color: '#444' }, beginAtZero: true }
                },
                plugins: { legend: { labels: { color: '#e0e0e0' } } }
            }
        });
    }

    function updateChart(history) {
        if (!populationChart) return;
        populationChart.data.labels = history.steps;
        populationChart.data.datasets[0].data = history.herbivores;
        populationChart.data.datasets[1].data = history.carnivores;
        populationChart.update('none');
    }
    
    // --- Initial Setup ---
    createParamUI();
    initChart();
    setLanguage('en');
    
    startBtn.addEventListener('click', startSimulation);
    pauseBtn.addEventListener('click', () => {
        isRunning = !isRunning;
        const lang = langToggle.checked ? 'ja' : 'en';
        if (isRunning) {
            pauseBtn.textContent = translations[lang].pause_btn.split(' / ')[0];
            gameLoop();
        } else {
            pauseBtn.textContent = translations[lang].pause_btn.split(' / ')[1];
        }
    });
    speedSlider.addEventListener('input', () => {
        const lang = langToggle.checked ? 'ja' : 'en';
        document.querySelector('[data-lang-key="speed_label"]').innerHTML = translations[lang].speed_label.replace('{val}', `<span id="speed_val">${speedSlider.value}</span>`);
    });
    langToggle.addEventListener('change', (e) => {
        setLanguage(e.target.checked ? 'ja' : 'en');
    });
    downloadPopCsvBtn.addEventListener('click', () => {
        window.location.href = '/download_population_csv';
    });
    downloadDistCsvBtn.addEventListener('click', () => {
        window.location.href = '/download_distribution_csv';
    });
});
