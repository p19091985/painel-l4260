# Compatibilidade e validação

## Ambiente avaliado

No Ubuntu 26.04.1 LTS, em amd64 e Python 3.14, a L4260 em rede respondeu à consulta IPP. O CUPS disponibilizou três filas do mesmo equipamento. O painel descobriu as três e consultou as preferências sem exigir um nome fixo. A gravação e a releitura com `lpoptions` usaram uma pasta de conta descartável.

| Fila | Leitura feita | Limites |
| --- | --- | --- |
| ESC/P-R 1.8.7-1, protocolo socket | 21 combinações de papel e qualidade, 26 formatos, dois modos de cor, três opções de verso, três ajustes numéricos e 114 restrições do PPD | A presença de uma fila não garante que o pacote atual ainda liste o modelo para um novo cadastro. |
| IPP Everywhere | Formato de mídia, tipo, cor, qualidade e lados pelos atributos IPP | A disponibilidade conjunta depende da impressora. |
| Classe automática | Capacidades IPP do CUPS mesmo sem acesso a um PPD pela linha de comando | O endereço do equipamento pode estar oculto. A consulta direta e o Web Config exigem outra fila com host acessível. |

A integração contínua executa testes simulados em Ubuntu 24.04. O DEB é independente de arquitetura e usa pacotes da distribuição. O Debian 13 também passou nos testes de instalação e interface descritos abaixo. A instalação no Debian 12 e no Linux Mint 22 ainda requer validação.

### Qualidade Econômica para A4 comum na versão 1.4.0

Uma fila IPP do CUPS anunciou as qualidades 3, 4 e 5. O equipamento em rede anunciou apenas 4 e 5. A [operação IPP Validate-Job](https://www.rfc-editor.org/rfc/rfc8011.html#section-4.2.3) verificou a combinação de A4, papel comum e qualidade com fidelidade obrigatória, sem criar trabalhos de impressão. O equipamento recusou 3 (rascunho) e aceitou 4 (normal) e 5 (alta) em PWG Raster, URF e ESC/P-R. A fila ESC/P-R local oferece PLAIN_NORMAL e PLAIN_HIGH.

**Econômica (painel)** usa a qualidade Normal da fila e aplica uma camada branca vetorial de 18% de opacidade na área visível de cada página da cópia temporária do PDF. O programa remove a cópia após o comando de impressão. A escolha fica no perfil ou na preferência local por fila. O efeito não se aplica às páginas de teste, aos trabalhos de outros programas nem às anotações interativas desenhadas sobre o conteúdo. A clareza das páginas foi verificada com Poppler. Não há medição de economia de tinta em papel.

### Assistente de gramatura na versão 1.3.0

O painel consulta as opções de qualidade do tipo escolhido em cada fila. Na leitura de teste, o ESC/P-R ofereceu Normal e Alta para papel comum. Uma das filas IPP anunciou também Econômica para esse tipo. As combinações foram verificadas por software, sem impressão física.

Os limites para papel comum e envelope nº 10 seguem a [página 252 do manual](https://files.support.epson.com/docid/cpd5/cpd59902.pdf#page=252). Para timbrados sobre papel comum o assistente adota a mesma faixa por precaução. Em papéis especiais, a gramatura isolada não comprova compatibilidade. O usuário deve confirmar o acabamento e a indicação do fabricante.

O assistente mostra o formato resultante, propõe envelope nº 10 para envelopes e volta a A4 ao trocar de um formato de envelope para folha. Conserva frente e verso automático apenas para A4 e Carta com margens nos tipos compatíveis. Verifica as restrições da fila antes de copiar a sugestão. A gramatura é uma preferência local e não muda a alimentação mecânica da impressora.

### Instalação da versão 1.2.0 no Debian 13

Em um contêiner Debian GNU/Linux 13 (trixie) amd64, o APT instalou o DEB original 1.1.0 e o atualizou para 1.2.0 usando as dependências da distribuição. O arquivo de menu passou no `desktop-file-validate`. A interface do pacote abriu em Xvfb com uma conta sem privilégios administrativos.

Os 24 testes automatizados e o roteiro gráfico do ZIP publicado passaram nesse mesmo ambiente. Após a remoção do pacote, o executável saiu do sistema e o banco de perfis criado pelo teste permaneceu no diretório da conta. O ensaio usou uma tela virtual e operações simuladas, sem conexão com uma impressora no contêiner.

## Comparação com o software da Epson

O [manual da L4260](https://files.support.epson.com/docid/cpd5/cpd59902.pdf) descreve as preferências do Windows a partir da página 70, as tarefas de manutenção e a consulta do contador no visor na página 188. O [manual ESC/P-R para Linux](https://download.ebz.epson.net/man/linux/escpr.html) orienta consultar as opções específicas de cada modelo pelo CUPS.

| Função | Implementação e critério |
| --- | --- |
| Papel e qualidade | O ESC/P-R combina tipo e qualidade em MediaType. A interface só oferece os sufixos presentes para o tipo escolhido. Tamanhos sem margens são opções do driver. |
| Cor e economia | O controle de brilho, contraste e saturação só aparece na fila ESC/P-R compatível. A qualidade econômica nativa depende de DRAFT. A opção Econômica (painel) clareia PDFs em A4 comum. O perfil econômico reduz o uso de papel com duas páginas por folha e escolhe monocromático, sem garantir economia de tinta. |
| ICC, gama, densidade, resolução, modo silencioso e impressão bidirecional | O PPD ESC/P-R avaliado não expôs controles independentes para esses recursos. A prévia ilustra os ajustes de cor. Não simula prova ICC. |
| Escala | A cópia vetorial temporária é dimensionada em torno do centro da página com pikepdf. A folha conserva suas dimensões. O modo de ajuste à página é enviado ao CUPS. |
| Trabalhos | Ações condicionadas às operações anunciadas pelo servidor e ao estado atual. Uma nova leitura verifica a fila e o trabalho antes da ação. A autorização final cabe ao CUPS. |
| Estado da impressora | Get-Printer-Attributes com tempo limite. A consulta real retornou estado, quatro estimativas de tinta e firmware. Não retornou contador ou caixa de manutenção. Dados ausentes e níveis desconhecidos não viram valores zero. |
| Verificação de jatos e limpeza | O [Epson Printer Utility](https://download.ebz.epson.net/man/linux/utility.html) descreve as funções na janela gráfica. Não foi encontrada uma interface documentada para dispará-las diretamente nesta L4260 pela rede. A abertura do programa exige confirmação. |
| Limpeza intensa, alinhamento e roletes | Orientações do visor. Confira [limpeza intensa](https://files.support.epson.com/docid/cpd5/cpd59902/source/printers/source/ink_functions/tasks/et2850_l4260/power_cleaning_lcd_et2850.html), [limpeza comum](https://files.support.epson.com/docid/cpd5/cpd59902/source/printers/source/ink_functions/tasks/et2850_l4260/cleaning_head_lcd_et2850.html) e [guia de papel](https://files.support.epson.com/docid/cpd5/cpd59902/source/printers/source/ink_functions/tasks/et2850_l4260/cleaning_paper_guide_et2850.html). |

## Decisões técnicas

- **CUPS e IPP.** A interface diferencia o estado da fila do estado físico. Quando a fila socket tem o mesmo host que uma fila IPP, usa o endereço IPP cadastrado. Sem esse par, tenta o caminho de impressão IPP convencional no mesmo host. O painel não envia comandos de manutenção à porta socket. Consulte [opções de impressão do CUPS](https://openprinting.github.io/cups/doc/options.html), [lpoptions](https://openprinting.github.io/cups/doc/man-lpoptions.html) e [operações IPP do CUPS](https://openprinting.github.io/cups/doc/spec-ipp.html).
- **ESC/P2, escputil e Gutenprint.** A documentação do [escputil do Gutenprint](https://manpages.debian.org/unstable/escputil/escputil.1.en.html) descreve comandos para impressoras Stylus e acesso direto ao dispositivo em operações de leitura. Isso não comprova compatibilidade com a L4260 em rede. O painel não testa sequências proprietárias.
- **SNMP.** A [Printer MIB v2](https://www.rfc-editor.org/info/rfc3805/) prevê informações de suprimentos e contadores. Não houve validação de objetos SNMP neste equipamento. A implementação usa IPP sem varredura de rede nem credenciais SNMP.
- **Compatibilidade futura.** A consulta IPP usa atributos do servidor sem depender do PPD. Uma Printer Application que exponha uma fila compatível pode usar esse caminho. Essa combinação ainda precisa de teste específico.
- **AppImage.** É viável empacotar o interpretador, Tcl/Tk, bibliotecas gráficas, pikepdf e os componentes de renderização. A conexão com o CUPS da máquina, os drivers, o utilitário da Epson e a compatibilidade de bibliotecas nativas continuam externos ou exigem testes por distribuição e arquitetura. A versão atual oferece DEB e ZIP.

## O que foi testado

- Abertura da interface em Xvfb, inclusive em janela de 700 × 500, troca de tema, seleção das três filas reais e leitura de dados da impressora.
- Gravação e releitura de preferências com diretório temporário, recuperação de valores anteriores, alterações externas, importação de JSON, persistência SQLite e restrições de combinações.
- Renderização das 17 páginas dos 16 testes, incluindo o verso. Comparação byte a byte do arquivo original. Simulação de parâmetros de impressão, cancelamento, retenção, retomada, falha de rede e ausência do programa da Epson.
- Instalação do pacote anterior, atualização, abertura e remoção em raiz isolada. A janela foi aberta sem privilégios administrativos.

## Validação física pendente

Nenhum trabalho foi enviado à impressora nos ensaios. Para uma validação manual posterior, confirme individualmente o envio do teste escolhido. Confira em papel o comprimento da régua, as margens, a qualidade, a frente e o verso. Para diagnóstico dos jatos, siga o [procedimento oficial](https://files.support.epson.com/docid/cpd5/cpd59902/source/troubleshooting/tasks/et2850_l4260/checking_product_et2850.html). O aplicativo da Epson estava ausente no ambiente avaliado e a integração de abertura foi simulada.

## Conferência da origem 1.1.0

O ZIP e o TAR.GZ da distribuição original contêm os mesmos 16 arquivos. Ambos passaram na verificação de integridade. Um clone temporário do bundle passou em `git fsck --full`. Cada arquivo versionado foi comparado com o arquivo correspondente de cada distribuição.

| Etapa | Commit no bundle original | Commit na cópia pública |
| --- | --- | --- |
| Painel inicial | `e7077e7b62400505a90b5611efae69a8e0f2709b` | [32f6726](https://github.com/p19091985/painel-l4260/commit/32f67269edc3f1b5288f8d9cae2788f2cfe05c6a) |
| Prévia e impressão A4, tag `v1.1.0` | `07fe11cb90fb1eaa395b4107a223fd1c1bdf5693` | [65718ad](https://github.com/p19091985/painel-l4260/commit/65718ad2d9a0630a7a1a28662a3cf77874b15fa6) |

Em cada par, a única diferença de conteúdo são duas linhas de `tests/test_manutencao.py`. A versão pública usa endereços reservados para documentação. Os dois commits originais continuam disponíveis no bundle. O instalador da release 1.1.0 é idêntico ao enviado na distribuição original. O PDF permanece idêntico nas duas versões do DEB e no ZIP de fontes da versão 1.2.0.

Para conferir a origem com uma cópia do bundle na raiz do repositório, execute os comandos abaixo. Eles apenas leem os arquivos.

```bash
git bundle verify painel-l4260.bundle
git bundle list-heads painel-l4260.bundle
sha256sum painel-l4260.bundle Teste_de_impressao_A4.pdf
```

| Arquivo de origem | SHA-256 |
| --- | --- |
| `painel-l4260.bundle` | `8caeb7b8dda6d04559aafb0b6e811be6c36f01b0ffd3f0fe8b9e88b72f505996` |
| `Teste_de_impressao_A4.pdf` | `69e697c43dacaca4ee8056347b9e2fa1d8fcb4506700df16ffd66775a4fd1834` |
