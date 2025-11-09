# Changelog

## 2025-11-08
- Criação de sandbox com utilitário para sobrepor grade em imagens.
- Adição de CLI parametrizável e testes automatizados com Pillow.
- Refatoração para suporte a `apply_grid` em memória e criação de visualizador Tkinter.
- Inclusão de análise de cores por quadrado com tolerância ajustável e visualizador interativo com destaque por similaridade.
- Adição de seletor de arquivo na interface interativa para facilitar escolha da imagem de referência.
- `main.py` passa a lançar o visualizador diretamente com parâmetros padrão e seletor de arquivo opcional.
- Revisão de UX do visualizador: layout vertical com slider sempre visível, campos centralizados para ajustar quantidades/tamanho dos quadrados, seções com rolagem (grade e destaque) e escala automática limitada a 1280x720.
- Adição de zoom com scroll, arraste com botão direito, botão “Mover grade” para reposicionamento direto e exibição de coordenadas X/Y ao passar o cursor sobre o painel de destaque; offsets configuráveis via interface/CLI e tintura complementar para quadrados fora da seleção.



## 2025-11-09
- Publicação inicial do projeto no repositório remoto com histórico de sandbox.
- Inclusão de .gitignore para excluir artefatos temporários.

