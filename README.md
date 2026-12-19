# API de Predição — Projeto de Treinamento

API de demonstração para servir previsões de um modelo de classificação, acompanhada de um script de treinamento com o conjunto de dados Iris.

## Componentes
- API criada com FastAPI.
- Validação de entrada com Pydantic.
- Carregamento do modelo na inicialização.
- Endpoint GET /health.
- Endpoint POST /predict.
- Script opcional para treinar e salvar um modelo de exemplo.

## Tecnologias
Python, FastAPI, Uvicorn, scikit-learn, joblib e NumPy.

## Instalação
Recomenda-se utilizar um ambiente virtual:

```bash
python -m venv .venv

# Windows
.venv\Scripts\activate

# Linux / macOS
source .venv/bin/activate

pip install -r requirements.txt
```

## Gerar o modelo de demonstração
```bash
python train_model.py
```

O script treina um Random Forest com o conjunto Iris e grava modelo.joblib.

## Iniciar a API
```bash
uvicorn main:app --reload
```

Documentação interativa: http://127.0.0.1:8000/docs.

## Exemplo de predição
POST /predict

```json
{
  "comprimento_sepala": 5.1,
  "largura_sepala": 3.5,
  "comprimento_petala": 1.4,
  "largura_petala": 0.2
}
```

> O projeto inclui um modelo substituto quando o arquivo treinado não está disponível. Nesse modo, as respostas não representam uma predição real confiável.

## Configuração e segurança
O caminho do modelo pode ser ajustado pela variável MODELO_PATH. Antes de disponibilizar a API publicamente, restrinja CORS ao domínio do frontend e revise autenticação, limites de requisição e tratamento de erros.

## Arquivos principais
| Arquivo | Finalidade |
| --- | --- |
| main.py | Aplicação FastAPI e endpoints |
| train_model.py | Treinamento do modelo Iris de exemplo |
| requirements.txt | Dependências Python |

Projeto de **iMarcia360**.