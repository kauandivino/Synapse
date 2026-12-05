"""Modelos próprios do AEGIS: inferência em Python puro a partir de pesos treinados (JSON versionado).

O treino acontece offline (synthsafe/ml/train.py, scikit-learn). Em produção não há
numpy/scikit-learn: o vetorizador TF-IDF e o classificador linear são reimplementados
aqui de forma idêntica e testados contra a implementação de referência.
"""
