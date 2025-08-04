# app.py
from flask import Flask, render_template, request, jsonify, make_response
import environment
import numpy as np
import io
import csv

app = Flask(__name__)
sim_env = None

@app.route('/')
def index():
    """メインページを表示"""
    return render_template('index.html')

@app.route('/start', methods=['POST'])
def start_simulation():
    """シミュレーションを開始またはリセットする"""
    global sim_env
    config = request.json
    
    for key, value in config.items():
        if isinstance(value, str) and value.lower() in ['true', 'false']:
            config[key] = value.lower() == 'true'
        elif isinstance(value, str):
            if '.' in value:
                try: config[key] = float(value)
                except ValueError: pass
            else:
                try: config[key] = int(value)
                except ValueError: pass

    sim_env = environment.Environment(config)
    return jsonify({"message": "Simulation initialized."})

@app.route('/step', methods=['GET'])
def simulation_step():
    """
    シミュレーションを1ステップ進め、状態を返す。
    個体数が0になった場合に終了フラグを立てる。
    """
    if sim_env is None:
        return jsonify({"error": "Simulation not started."}), 400
    
    try:
        sim_env.step()

        animals_data = [
            {"x": a.x, "y": a.y, "species": a.species, "energy": a.energy}
            for a in sim_env.animals
        ]
        
        herb_count = sum(1 for a in sim_env.animals if a.species == 'Herbivore')
        carn_count = sum(1 for a in sim_env.animals if a.species == 'Carnivore')

        stats = {
            "step": sim_env.current_step,
            "herbivores": herb_count,
            "carnivores": carn_count,
            "plants": len(sim_env.plants)
        }

        # --- 新機能: 絶滅判定 ---
        # 肉食動物と草食動物の両方が0になったかチェック
        simulation_over = (herb_count == 0 and carn_count == 0 and sim_env.current_step > 0)
        # -------------------------

        return jsonify({
            "animals": animals_data,
            "plants": list(sim_env.plants),
            "stats": stats,
            "simulation_over": simulation_over, # 終了フラグをフロントエンドに渡す
            "history": {
                "steps": list(sim_env.history["steps"]),
                "herbivores": list(sim_env.history["herbivores"]),
                "carnivores": list(sim_env.history["carnivores"]),
            },
            "max_energy": sim_env.params['reproduce_energy_req']
        })
    except Exception as e:
        import traceback
        print(traceback.format_exc())
        return jsonify({"error": f"A server-side error occurred: {str(e)}"}), 500

@app.route('/download_population_csv')
def download_population_csv():
    """個体数推移データをCSV形式でダウンロードさせる。"""
    if sim_env is None or not sim_env.population_history['steps']:
        return "No simulation data available.", 404

    si = io.StringIO()
    cw = csv.writer(si)
    cw.writerow(['step', 'herbivores', 'carnivores'])
    
    steps = sim_env.population_history['steps']
    herbivores = sim_env.population_history['herbivores']
    carnivores = sim_env.population_history['carnivores']
    cw.writerows(zip(steps, herbivores, carnivores))
    
    output = make_response(si.getvalue())
    output.headers["Content-Disposition"] = "attachment; filename=population_data.csv"
    output.headers["Content-type"] = "text/csv"
    return output

@app.route('/download_distribution_csv')
def download_distribution_csv():
    """各マスの動物滞在頻度データをCSV形式でダウンロードさせる。"""
    if sim_env is None:
        return "No simulation data available.", 404

    si = io.StringIO()
    cw = csv.writer(si)
    cw.writerow(['x', 'y', 'herbivore_visits', 'carnivore_visits'])
    
    for y in range(sim_env.height):
        for x in range(sim_env.width):
            herb_visits = sim_env.herbivore_cell_visits[y, x]
            carn_visits = sim_env.carnivore_cell_visits[y, x]
            cw.writerow([x, y, herb_visits, carn_visits])
    
    output = make_response(si.getvalue())
    output.headers["Content-Disposition"] = "attachment; filename=distribution_data.csv"
    output.headers["Content-type"] = "text/csv"
    return output

if __name__ == '__main__':
    app.run(debug=True)
