# Opcional: gera um modelo de exemplo (Iris) para testar o fluxo completo.
# Quando tiver o modelo real, salve-o neste mesmo formato (dicionário).
import joblib
from sklearn.datasets import load_iris
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split

dados = load_iris()
X_treino, X_teste, y_treino, y_teste = train_test_split(
    dados.data, dados.target, test_size=0.2, random_state=42
)

modelo = RandomForestClassifier(random_state=42)
modelo.fit(X_treino, y_treino)
print(f"Acurácia no teste: {modelo.score(X_teste, y_teste):.2%}")

joblib.dump(
    {"modelo": modelo, "classes": list(dados.target_names), "versao": "iris-v1"},
    "modelo.joblib",
)
