# Direito de Macau em Lean

[繁體中文](README.md) · [Portal público](web/README.md#português) · [Estudos](REPORT.md) · [Leitor local](site/index.html) · [Resultados](results/release.json)

O [portal público](web/README.md#português) apresenta 31 estudos em chinês tradicional e português. Permite conferir as parcelas, experimentar os cálculos da remuneração e das propostas de candidatura e comparar os textos da Lei Básica e do Boletim Oficial. Pode ser consultado localmente ou publicado em Cloudflare Workers.

**O artigo 2.º tem um n.º 2?** No [acordo aéreo com o Camboja](site/index.html#law/20250), a remissão no n.º 4 do artigo 4.º conduz ao artigo 2.º em chinês e ao artigo 3.º em português e inglês. Só o segundo destino tem um n.º 2. Veja [as duas remissões e a cláusula de interpretação](REPORT.md#air).

**Numeração das dívidas ou indicação das provas?** O artigo 986.º, n.º 3, do Código de Processo Civil remete para o artigo 982.º em chinês e para o 981.º em português. Ambos têm um n.º 2. [Compare as páginas com a publicação de 1999](REPORT.md#procedure).

**Nove parcelas e mil patacas de diferença.** O total declarado nas duas línguas coincide. Compare [as nove verbas do Despacho n.º 200/2014](site/index.html#law/34815) e [os pressupostos da demonstração](REPORT.md#payments).

**Mais assinaturas, mas uma percentagem menor?** O texto original do Anexo I da Lei Básica indica um mínimo de 50 membros de uma comissão de 300. A alteração de 2012 indica 66 em 400. O segundo limiar é inferior em termos relativos. Admitindo uma só nomeação por membro, o máximo aritmético continua a ser seis candidaturas. Veja o [texto oficial](https://bo.dsaj.gov.mo/bo/i/1999/leibasicapt/default.asp#an1) e a [demonstração em Lean](MacauLaw/Annex.lean).

O projecto adapta a metodologia de [Hong Kong Law in Lean](https://github.com/reowszer/hong-kong-law-lean) às fontes e às línguas de Macau. As listas incluem legislação anterior e posterior ao estabelecimento da RAEM, despachos, avisos e outros diplomas. A inclusão no catálogo não determina a vigência.

## Verificação de Dezembro de 2026

Cada catálogo oficial contém 46 121 linhas. As datas de publicação vão de 15 de Abril de 1872 a 9 de Dezembro de 2026. A [vista por ano](site/index.html#research/coverage) permite distinguir as fontes disponíveis.

| Verificação | Resultado | Evidência |
|---|---:|---|
| Registos do Boletim | **46 206** | [Correspondência com os catálogos](results/listing.tsv.gz) |
| Registos com entradas nas duas línguas | 46 033 | [Método de associação](results/coverage.tsv) |
| Texto legível nas duas páginas electrónicas | **30 351** | [Edições e fontes](data/editions.tsv.gz) |
| Ficheiros reconstituídos pelo Lean e comparados byte a byte | **123 009 / 123 009** | [Comprimento e SHA-256](results/roundtrip.tsv) |
| Conteúdos distintos e respectivo volume | 122 991 ficheiros, 32 720 644 894 bytes | [Resultados](results/release.json) |
| Nós da estrutura verificados pelo Lean | 787 203 | [Árvores](results/trees.tsv.gz) |
| Remissões internas explícitas e ligações à Lei Básica verificadas | 52 450 | [Resultados individuais](results/addresses.tsv.gz) |
| Pares de diploma e artigo de destino com localização única nas duas línguas | 25 764 | [53 pesquisas sem destino único](results/lookup-review.tsv) |

Há ainda 1 179 registos com texto electrónico numa língua, 10 797 com PDF individual, 5 com extractos, 1 805 com acesso à edição integral e 2 069 apenas com dados do catálogo. Uma correspondência entre catálogos não garante a existência de duas traduções. A verificação dos bytes abrange os ficheiros guardados, incluindo páginas dos catálogos e fichas LegisMac. Exclui originais que não foi possível obter.

A Lei Básica conta separadamente, com 145 artigos e 220 regras seleccionadas. Incluindo-a, há 30 352 registos com texto nas duas línguas. O repositório inclui [140 registos para leitura e pesquisa locais](site/index.html#home?format=reading). Entre os exemplos encontram-se o [verbete de inscrição](REPORT.md#verbete), a [rectificação do Decreto n.º 58/78](REPORT.md#collision) e a [localização dos títulos impressos](REPORT.md#issue-scans).

## Utilização

Abra [site/index.html](site/index.html) num navegador recente e seleccione **Português**. Não é necessário servidor. Pesquise por designação, número ou palavra-chave. Filtre por ano, tipo, estado e fonte. Pode consultar apenas os [registos com texto extraído nas duas línguas](site/index.html#home?format=parallel) ou distinguir [PDF de um diploma](site/index.html#home?format=pdf), [extractos](site/index.html#home?format=extract), [edições completas](site/index.html#home?format=volume) e [registos sem texto](site/index.html#home?format=listing). Pode comparar os dois textos da Lei Básica, alterar pressupostos e observar os efeitos nos exemplos sobre votação e exercício de cargos.

Veja a [cobertura por ano](site/index.html#research/coverage) e abra a lista de cada fonte. Para as páginas verificadas, pode [pesquisar pelo número impresso](site/index.html#home?format=scans&q=4208).

Seleccione [Textos incluídos](site/index.html#home?format=reading) e active **Texto integral local** para pesquisar nos estudos guardados no repositório.

**Edição de texto em ZIP**. Extraia toda a pasta e abra o mesmo ficheiro `site/index.html`. A opção **Texto integral local** permite pesquisar em todos os textos extraídos, sem instalar o Lean. Os registos sem texto pesquisável continuam acessíveis por título e sumário. Os PDF originais ficam na máquina que gerou a cópia completa. As ligações oficiais requerem Internet. [Criar o ZIP](docs/REPRODUCE.md#reader-zip).

## Como interpretar os resultados

- **Integridade**. O Lean reconstitui os bytes guardados. A [prova do esquema de codificação](MacauLaw/Encoding.lean) abrange qualquer sequência de blocos. Comparam-se o comprimento, o conteúdo e o SHA-256. A comparação não autentica assinaturas digitais.
- **Estrutura**. O índice usa o identificador oficial quando existe e distingue as associações locais de diplomas históricos. O Lean verifica o destino das remissões internas explícitas e das ligações para a Lei Básica. Verificam-se as hierarquias e procuram-se possíveis divergências de remissões, montantes, prazos e percentagens. Os indícios exigem revisão humana.
- **Modelos**. Há 220 regras seleccionadas para os 145 artigos da Lei Básica. As demonstrações valem nos pressupostos indicados. Os anexos e as alterações são tratados separadamente.

## Reproduzir

Use Python 3.12, Node.js 22 ou posterior, Lean 4.36.0, curl, zstd e tar.

```sh
python3 -m venv .cache/env
.cache/env/bin/python -m pip install -r requirements.txt
scripts/bootstrap-lean.sh
scripts/check.sh --offline
scripts/check.sh --proofs
scripts/check.sh
python3 scripts/lookup.py BL --lang pt --article 46 --text
```

Para reconstituir os resultados da mesma edição, use `.cache/env/bin/python scripts/replay.py .cache` com os originais e os módulos guardados. O programa escreve numa pasta temporária e compara os resultados com os publicados. Para localizar e conferir um diploma, use `python3 scripts/lookup.py 45888 --verify`.

Para gerar os textos e repetir a verificação completa, execute `scripts/current.sh --roundtrip`. A recolha pode demorar várias horas e ocupar dezenas de gigabytes. A execução normal reutiliza a cache. Consulte as [instruções de reprodução](docs/REPRODUCE.md) antes de actualizar a recolha.

Fontes da Direcção dos Serviços de Assuntos de Justiça — [catálogo em português](https://www.bo.dsaj.gov.mo/pt/legis/list/a/), [catálogo em chinês](https://www.bo.dsaj.gov.mo/cn/legis/list/a/), [LegisMac](https://search.bo.dsaj.gov.mo/) e [Lei Básica](https://bo.dsaj.gov.mo/bo/i/1999/leibasicapt/default.asp). Aplicam-se as condições das fontes originais. Estudo independente, sem certificação oficial ou aconselhamento jurídico. Confirme o Boletim Oficial, as alterações, disposições transitórias e interpretações aplicáveis à data relevante.
