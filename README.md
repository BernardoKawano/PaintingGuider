## Grade sobre imagem

### Uso rápido
- Instale dependências: `pip install -r sandbox/requirements.txt`.
- Abrir diretamente o visualizador interativo com parâmetros padrão (40x60, cor branca semitransparente, janela ajustada para até 1280x720): `python sandbox/main.py`. Ao iniciar, selecione a imagem desejada na janela exibida.
- Personalizar parâmetros (opcional): `python sandbox/main.py --h 80 --v 60 --cor 255,0,0 --opacidade 200 --largura 2 --tamanho-janela 1920,1080 --tolerancia-inicial 25 --offset-x 12 --offset-y -8 --imagem caminho/entrada.png`.
- Visualizador também pode ser acessado diretamente: `python sandbox/viewer.py [caminho/entrada.png] --h 4 --v 3 [--cor ... --opacidade ... --largura ... --tamanho-janela largura,altura --tolerancia-inicial valor --offset-x px --offset-y px]`. Interface vertical com slider + status no topo, campos centralizados (incluindo offsets) e botão “Mover grade” para alternar modo de reposicionamento via arraste com botão esquerdo; rolagem independente para `Grade Interativa` (esquerda) e `Destaque Similaridade` (direita), suporte a zoom via scroll, arraste com botão direito e exibição de coordenadas ao passar o mouse sobre o painel da direita.
- Workflow sugerido: selecione a imagem, ajuste offsets/contagens e clique “Aplicar”; ative “Mover grade” para reposicionar interativamente (arraste com botão esquerdo e finalize clicando novamente), use scroll para zoom e botão direito para navegar, depois selecione quadrados na coluna esquerda para ver os destaques na direita com tintura complementar (cores não similares são colorizadas com a cor oposta da seleção).

### Testes
- Execute `pytest` a partir de `sandbox/`.

### Próximos passos
- Interface já destaca quadrados com cores semelhantes; futuras etapas podem incorporar ajustes visuais adicionais ou exportação de relatórios.


