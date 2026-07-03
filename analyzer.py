# analyzer.py — Análise de Livros Mais Vendidos da Amazon

import pandas as pd
import matplotlib.pyplot as plt
import matplotlib
import seaborn as sns
import os

matplotlib.use("Agg")

# Configurações visuais
sns.set_theme(style="whitegrid")
CHARTS_DIR = "charts"
os.makedirs(CHARTS_DIR, exist_ok=True)


def load_data(filepath: str) -> pd.DataFrame:
    """Carrega e valida o CSV."""
    df = pd.read_csv(filepath)
    print(f"✅ Dataset carregado: {len(df)} livros | {df['Year'].nunique()} anos\n")
    return df


def overview(df: pd.DataFrame):
    """Visão geral do dataset."""
    print("=" * 50)
    print("📊 VISÃO GERAL DO DATASET")
    print("=" * 50)
    print(f"Total de registros : {len(df)}")
    print(f"Período            : {df['Year'].min()} – {df['Year'].max()}")
    print(f"Gêneros            : {', '.join(df['Genre'].unique())}")
    print(f"Avaliação média    : {df['User Rating'].mean():.2f} ⭐")
    print(f"Preço médio        : ${df['Price'].mean():.2f}")
    print(f"Média de reviews   : {df['Reviews'].mean():,.0f}")
    print()


def top_authors(df: pd.DataFrame, top_n: int = 5):
    """Autores com mais aparições na lista."""
    print("=" * 50)
    print(f"✍️  TOP {top_n} AUTORES COM MAIS LIVROS NA LISTA")
    print("=" * 50)
    top = df['Author'].value_counts().head(top_n)
    for i, (author, count) in enumerate(top.items(), 1):
        print(f"  {i}. {author} — {count} livro(s)")
    print()

    # Gráfico
    fig, ax = plt.subplots(figsize=(8, 4))
    top.plot(kind="barh", ax=ax, color=sns.color_palette("Blues_r", len(top)))
    ax.set_title(f"Top {top_n} Autores com Mais Livros na Lista", fontsize=13, fontweight="bold")
    ax.set_xlabel("Nº de aparições")
    ax.invert_yaxis()
    plt.tight_layout()
    plt.savefig(f"{CHARTS_DIR}/top_autores.png", dpi=150)
    plt.close()
    print(f"  📈 Gráfico salvo em {CHARTS_DIR}/top_autores.png\n")


def genre_analysis(df: pd.DataFrame):
    """Comparação entre Fiction e Non Fiction."""
    print("=" * 50)
    print("📚 ANÁLISE POR GÊNERO")
    print("=" * 50)
    stats = df.groupby("Genre").agg(
        Quantidade=("Name", "count"),
        Avaliacao_Media=("User Rating", "mean"),
        Preco_Medio=("Price", "mean"),
        Reviews_Medios=("Reviews", "mean")
    ).round(2)
    print(stats.to_string())
    print()

    # Gráfico de pizza
    fig, axes = plt.subplots(1, 2, figsize=(10, 4))
    counts = df['Genre'].value_counts()
    counts.plot(kind="pie", ax=axes[0], autopct="%1.1f%%",
                colors=["#4C72B0", "#DD8452"], startangle=90)
    axes[0].set_title("Distribuição por Gênero")
    axes[0].set_ylabel("")

    # Avaliação média por gênero
    df.groupby("Genre")["User Rating"].mean().plot(
        kind="bar", ax=axes[1], color=["#4C72B0", "#DD8452"], rot=0)
    axes[1].set_title("Avaliação Média por Gênero")
    axes[1].set_ylabel("Avaliação (0-5)")
    axes[1].set_ylim(4, 5)

    plt.tight_layout()
    plt.savefig(f"{CHARTS_DIR}/generos.png", dpi=150)
    plt.close()
    print(f"  📈 Gráfico salvo em {CHARTS_DIR}/generos.png\n")


def top_rated(df: pd.DataFrame, top_n: int = 5):
    """Livros com maior avaliação e mais reviews."""
    print("=" * 50)
    print(f"⭐ TOP {top_n} LIVROS MAIS BEM AVALIADOS")
    print("=" * 50)
    top = df.sort_values(["User Rating", "Reviews"], ascending=False).drop_duplicates("Name").head(top_n)
    for _, row in top.iterrows():
        print(f"  ⭐ {row['User Rating']} | {row['Reviews']:>7,} reviews | {row['Name']} — {row['Author']}")
    print()


def price_analysis(df: pd.DataFrame):
    """Distribuição de preços."""
    print("=" * 50)
    print("💰 ANÁLISE DE PREÇOS")
    print("=" * 50)
    print(f"  Preço mínimo : ${df['Price'].min()}")
    print(f"  Preço máximo : ${df['Price'].max()}")
    print(f"  Preço médio  : ${df['Price'].mean():.2f}")
    print(f"  Mediana      : ${df['Price'].median():.2f}")
    print()

    fig, ax = plt.subplots(figsize=(8, 4))
    sns.histplot(df['Price'], bins=10, kde=True, ax=ax, color="#4C72B0")
    ax.set_title("Distribuição de Preços dos Bestsellers", fontsize=13, fontweight="bold")
    ax.set_xlabel("Preço ($)")
    ax.set_ylabel("Frequência")
    plt.tight_layout()
    plt.savefig(f"{CHARTS_DIR}/precos.png", dpi=150)
    plt.close()
    print(f"  📈 Gráfico salvo em {CHARTS_DIR}/precos.png\n")


def yearly_trend(df: pd.DataFrame):
    """Tendência de avaliação e reviews ao longo dos anos."""
    print("=" * 50)
    print("📅 TENDÊNCIA ANUAL")
    print("=" * 50)
    trend = df.groupby("Year").agg(
        Livros=("Name", "count"),
        Avaliacao_Media=("User Rating", "mean"),
        Reviews_Medios=("Reviews", "mean")
    ).round(2)
    print(trend.to_string())
    print()

    fig, ax1 = plt.subplots(figsize=(10, 4))
    ax2 = ax1.twinx()
    trend["Reviews_Medios"].plot(ax=ax1, color="#4C72B0", marker="o", label="Reviews médios")
    trend["Avaliacao_Media"].plot(ax=ax2, color="#DD8452", marker="s", linestyle="--", label="Avaliação média")
    ax1.set_title("Tendência Anual — Reviews e Avaliação", fontsize=13, fontweight="bold")
    ax1.set_ylabel("Reviews médios", color="#4C72B0")
    ax2.set_ylabel("Avaliação média", color="#DD8452")
    ax2.set_ylim(4, 5)
    fig.legend(loc="upper left", bbox_to_anchor=(0.1, 0.9))
    plt.tight_layout()
    plt.savefig(f"{CHARTS_DIR}/tendencia_anual.png", dpi=150)
    plt.close()
    print(f"  📈 Gráfico salvo em {CHARTS_DIR}/tendencia_anual.png\n")


def main():
    print("\n🔍 AMAZON BESTSELLERS ANALYZER")
    print("=" * 50 + "\n")

    df = load_data("bestsellers.csv")

    overview(df)
    top_authors(df)
    genre_analysis(df)
    top_rated(df)
    price_analysis(df)
    yearly_trend(df)

    print("=" * 50)
    print("✅ Análise concluída! Gráficos salvos na pasta /charts")
    print("=" * 50 + "\n")


if __name__ == "__main__":
    main()
