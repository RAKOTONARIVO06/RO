from flask import Flask, render_template, request, redirect
import pandas as pd
from utils.calculs import calculs_pert
import plotly.graph_objs as go
import plotly
import json

app = Flask(__name__)
df_global = pd.DataFrame(columns=['Nom', 'Durée', 'Prédécesseurs'])

@app.route('/', methods=['GET', 'POST'])
def index():
    global df_global

    if request.method == 'POST':
        nom = request.form['nom']
        duree = int(request.form['duree'])
        predecesseurs = request.form['predecesseurs']
        predecesseurs = [t.strip() for t in predecesseurs.split(',') if t.strip()]

        # Supprimer si le nom existe déjà (modification)
        df_global = df_global[df_global['Nom'] != nom]

        # Ajouter la nouvelle tâche
        df_global = pd.concat([df_global, pd.DataFrame([{
            'Nom': nom,
            'Durée': duree,
            'Prédécesseurs': predecesseurs
        }])], ignore_index=True)

    if not df_global.empty:
        df = calculs_pert(df_global.copy())

        # Préparation pour affichage HTML dans le tableau
        df_display = df.copy()
        df_display['Prédécesseurs'] = df_display['Prédécesseurs'].apply(
            lambda x: ', '.join(x) if isinstance(x, list) and x else ''
        )
        df_display['Successeurs'] = df_display['Successeurs'].apply(
            lambda x: ', '.join(x) if isinstance(x, list) and x else ''
        )
        df_display['Marge libre'] = df_display['Marge libre'].round(2)

        # Création du diagramme de Gantt (plus tôt + plus tard superposés)
        bars = []

        for i, row in df.iterrows():
            # Chemin au plus tard (en orange clair, au-dessus)
            bars.append(go.Bar(
                x=[row['Durée']],
                y=[row['Nom']],
                orientation='h',
                base=row['Début au plus tard'],
                marker=dict(color='rgba(255,165,0,0.6)'),
                name='Au plus tard',
                hoverinfo='text',
                text=f"{row['Nom']} (tard)",
                width=0.4,
                offset=-0.2,
                showlegend=i==0  # Affiche une fois la légende
            ))

        for i, row in df.iterrows():
            # Chemin au plus tôt (rouge si critique, bleu sinon, en dessous)
            color = 'crimson' if row['Marge'] == 0 else 'skyblue'
            bars.append(go.Bar(
                x=[row['Durée']],
                y=[row['Nom']],
                orientation='h',
                base=row['Début au plus tôt'],
                marker=dict(color=color),
                name='Critique' if row['Marge'] == 0 else 'Au plus tôt',
                hoverinfo='text',
                text=f"{row['Nom']} (tôt)",
                width=0.4,
                offset=0.2,
                showlegend=i==0  # Affiche une fois la légende
            ))

        layout = go.Layout(
            title='Diagramme de Gantt – Superposition tôt/tard (tard au-dessus)',
            barmode='overlay',
            xaxis=dict(title='Jours',
                       side='top', 
                       showgrid=True,          # 👈 active la grille verticale
                       gridcolor='lightgray',  # 👈 couleur des lignes
                       gridwidth=1          # 👈 épaisseur des lignes
                       ),
           
            yaxis=dict(autorange='reversed',
                       showgrid=True,          # 👈 active la grille horizontale
                       gridcolor='lightgray',
                       gridwidth=1
                       ),
            height=500 + 40 * len(df),
            plot_bgcolor='#ffffff',
            legend=dict(orientation='h', y=-0.3),
            margin=dict(t=100, b=50, l=100, r=50)
        )

        fig = go.Figure(data=bars, layout=layout)
        gantt_json = json.dumps(fig, cls=plotly.utils.PlotlyJSONEncoder)


        return render_template('index.html',
                               df=df_display.to_dict(orient='records'),
                               plot=gantt_json)

    return render_template('index.html', df=None, plot=None)

@app.route('/delete/<nom>')
def delete_task(nom):
    global df_global
    df_global = df_global[df_global['Nom'] != nom]
    return redirect('/')

if __name__ == '__main__':
    app.run(debug=True)
