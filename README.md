# Painel L4260 para Linux

[![Testes e pacote](https://github.com/p19091985/painel-l4260/actions/workflows/testes.yml/badge.svg?branch=main)](https://github.com/p19091985/painel-l4260/actions/workflows/testes.yml)
[**Baixar instalador DEB**](https://github.com/p19091985/painel-l4260/releases/download/v1.4.0/painel-l4260_1.4.0_all.deb) · [**ZIP dos fontes**](https://github.com/p19091985/painel-l4260/releases/download/v1.4.0/Painel-L4260-1.4.0.zip) · [Todas as versões](https://github.com/p19091985/painel-l4260/releases)

Configure a Epson EcoTank L4260, imprima PDFs e acompanhe a fila do CUPS em uma interface em português brasileiro. O painel consulta as opções do driver instalado e usa IPP para ler informações da impressora quando há um endereço de rede direto.

Projeto independente, sem vínculo oficial com a Epson. Os nomes comerciais pertencem a seus respectivos titulares.

![Janela principal com seleção de fila e opções de impressão](docs/principal.png)

As capturas mostram o aplicativo em execução com a opção `--demo`. Nesse modo o painel usa dados simulados e um banco temporário, sem acesso à impressora ou gravação de preferências permanentes.

## Instalar ou atualizar

Em Ubuntu, Linux Mint ou Debian com Python 3.10 ou superior e as dependências disponíveis, baixe o DEB na [release 1.4.0](https://github.com/p19091985/painel-l4260/releases/tag/v1.4.0). Na pasta do download, execute os comandos abaixo.

```bash
sudo apt install ./painel-l4260_1.4.0_all.deb
painel-l4260
```

O menu de aplicativos também oferece **Painel L4260**. Abra a janela com sua conta normal. O pacote mantém o nome e o comando da versão 1.1.0. Para remover, execute `sudo apt remove painel-l4260`. As preferências da conta e os perfis pessoais permanecem disponíveis.

### Usar o ZIP sem instalar o painel

O ZIP inclui o código-fonte e os recursos. Instale as bibliotecas e ferramentas da distribuição e execute a partir da pasta extraída.

```bash
sudo apt install python3-tk python3-cups python3-pil python3-pil.imagetk \
  python3-reportlab python3-pikepdf cups cups-client cups-ipp-utils \
  poppler-utils fonts-dejavu-core xdg-utils unzip
unzip Painel-L4260-1.4.0.zip
cd Painel-L4260-1.4.0
/usr/bin/python3 painel.py --demo
/usr/bin/python3 main.py
```

## Escolher a fila

1. Confira as filas com `lpstat -p -d`. Se ainda precisar cadastrar a impressora, use **Impressoras** nas configurações do Linux ou a [administração local do CUPS](http://localhost:631/admin).
2. Para usar os ajustes de cor do ESC/P-R, instale `sudo apt install printer-driver-escpr` e escolha o modelo correspondente à L4260 quando estiver disponível. Uma fila IPP Everywhere pode funcionar sem esse driver. É possível manter as duas.
3. Abra o painel e clique em **Recarregar**. A primeira busca prioriza a L4260 com ESC/P-R. A lista aceita outros nomes de fila. A seleção é lembrada localmente. Para mudar o padrão da sua conta, use **Impressão e fila → Definir como padrão** e confirme.
4. Consulte **Impressão e fila** para identificar driver, protocolo, host informado pelo CUPS e trabalhos pendentes. O endereço pode estar oculto em uma fila gerenciada automaticamente. O painel não remove filas.

## Imprimir e guardar preferências

| Aba | Uso |
| --- | --- |
| Principal | Escolha tamanho, tipo de papel, gramatura, qualidade, cor, frente e verso, orientação, cópias e escala. Os tamanhos sem margens aparecem na própria lista de formatos. |
| Avançadas | Ajuste brilho, contraste e saturação entre −25 e +25 nas filas ESC/P-R compatíveis. A ilustração reage às alterações e serve como referência aproximada. |
| Impressão e fila | Imprima um PDF, acompanhe os trabalhos, consulte o histórico local e recupere os ajustes anteriores. A fila é atualizada a cada 12 segundos. |
| Manutenção | Leia as estimativas de tinta, estado, alertas e firmware via IPP, quando informados. Abra o Web Config ou consulte os guias do visor e do Epson Printer Utility. |
| Testes de impressão | Escolha entre 16 PDFs. Veja a prévia, amplie, exporte ou confirme a impressão. |
| Perfis | Use nove predefinições ou crie, edite, duplique, exclua, importe e exporte perfis JSON. |

**Aplicar** grava as opções do driver no CUPS para a conta atual e salva o layout do documento no painel. Outros aplicativos podem substituir as preferências do CUPS. **OK** salva e fecha. **Reverter** descarta as edições da tela. **Cancelar** fecha após confirmar o descarte. **Restaurar padrões** propõe A4 comum, qualidade normal, cores neutras e impressão só na frente. Confira antes de aplicar.

**Exemplo de documento acadêmico.** Em **Perfis**, selecione **Impressão acadêmica → Usar**. Confira o verso pela borda longa e a escala de cinza. Clique em **Imprimir PDF** para enviar uma vez com os ajustes exibidos. Para guardar uma variação, volte a **Perfis → Criar**. Para atualizar um perfil existente, selecione-o, use **Editar** e confirme a substituição pelos ajustes da tela.

### Gramatura e qualidade

1. Em **Principal → Gramatura do papel**, digite o valor em g/m² ou escolha um dos exemplos. Confira o tipo na embalagem.
2. Selecione a qualidade desejada. Para sulfite A4 de 75 g/m², por exemplo, escolha **Papel comum** e **Normal**. Use **Alta** quando precisar de mais detalhes.
3. Confira o tamanho e os lados na prévia. **Usar sugestão** leva os ajustes à tela principal. Clique em **Aplicar** para salvar. Para apagar o valor, reabra o assistente e escolha **Remover gramatura**.

O [manual da L4260, p. 252](https://files.support.epson.com/docid/cpd5/cpd59902.pdf#page=252) indica **64 a 90 g/m²** para papel comum e **75 a 100 g/m²** para envelopes nº 10 de papel comum. O assistente usa a faixa de papel comum para timbrados de mesma base. Os valores na lista são exemplos de gramatura, sem garantia de compatibilidade.

Se a embalagem indicar 120 ou 180 g/m², confira o material. O assistente bloqueia esses pesos para papel comum. Para papéis especiais, confirme o acabamento e a indicação de uso em jato de tinta. Só escolha fotográfico se esse for o papel carregado. O assistente considera as [restrições de frente e verso e impressão sem margens](https://files.support.epson.com/docid/cpd5/cpd59902.pdf#page=56) e as opções da fila.

A gramatura fica salva no painel por fila e tipo de papel e pode ser incluída em perfis. Apenas as opções aceitas pelo driver, como tipo, qualidade e formato, seguem para o CUPS. Na fila ESC/P-R verificada, as qualidades nativas para papel comum são **Normal** e **Alta**. Os fotográficos premium, semibrilhante e brilhante também oferecem **Econômica**. Em IPP, a seleção depende dos atributos anunciados pela fila.

### Econômica para A4 comum

Em **Principal**, escolha **A4 → Papel comum → Qualidade → Econômica (painel)**. A opção também aparece no assistente de gramatura. Use **Imprimir PDF** para uma impressão com esses ajustes ou **Aplicar** para guardá-los na conta. Para desligar o efeito, selecione **Normal**. O painel também o desativa ao sair de A4 comum.

O painel clareia o conteúdo das páginas em uma cópia temporária, preservando o arquivo original, o tamanho do papel e a seleção de cores. O driver recebe qualidade **Normal**. A camada branca de 18% de opacidade é uma escolha de apresentação para rascunhos. O consumo real de tinta depende do conteúdo e da impressora. Prefira Normal para códigos de barras, letras pequenas e linhas finas.

O efeito vale só para PDFs enviados pelo painel. Outros aplicativos e as páginas de teste seguem sem o clareamento. A fila IPP pode listar **Rascunho (fila IPP)** mesmo quando o equipamento recusa esse pedido. Na L4260 avaliada, escolha **Econômica (painel)** para obter a cópia mais clara.

![Assistente com A4 comum de 75 g/m² em Econômica (painel)](docs/gramatura.png)

**Exemplo de fotografia.** Use **Fotografia sem margens** e escolha o formato do papel carregado. O perfil abre uma proposta para papel fotográfico premium. Confira se o acabamento corresponde ao papel carregado.

![Ajustes avançados no tema escuro](docs/escuro.png)

### Testar sem alterar os padrões

O [PDF A4 original](Teste_de_impressao_A4.pdf) foi preservado integralmente. A seleção inclui também impressão colorida, monocromática, ciano, magenta, amarelo, preto, cinza, gradientes, nitidez, fontes pequenas, alinhamento gráfico, margens, régua de 10 cm, frente e verso e uma página de baixa cobertura.

![Seleção de teste gráfico e prévia do PDF](docs/testes.png)

Cada teste usa uma cópia em papel A4 comum, com escala de 100% e uma página por face. O teste duplex envia duas páginas pela borda longa. Para conferir a escala, meça a distância entre as marcas 0 e 10 com uma régua. Os testes de cor podem combinar tintas por decisão do driver. Para verificar os jatos, use o padrão produzido pela própria impressora.

### Manutenção assistida

![Guia de manutenção assistida](docs/manutencao.png)

A consulta IPP é somente leitura. A fila pode estar livre mesmo com a impressora desligada. Confira visualmente a tinta nos tanques. Quando o contador não vier por IPP, abra **Definições → Contador de Imprimir** no visor.

**Verificar jatos** e **Limpar cabeçote** mostram instruções e oferecem a abertura do [Epson Printer Utility](https://download.ebz.epson.net/man/linux/utility.html), se instalado. Procure o pacote opcional para Linux no [centro de downloads da Epson](https://download-center.epson.com/search/?region=BR). Sem o programa, siga o guia pelo visor. A confirmação da operação física ocorre no utilitário ou na impressora. O painel não inicia ciclos de manutenção.

A limpeza consome tinta. Verifique o padrão antes de decidir. Para limpeza intensa, alinhamento e guia de papel, consulte os cuidados no [manual da L4260](https://files.support.epson.com/docid/cpd5/cpd59902.pdf). Consulte também a [avaliação técnica e os limites do suporte Linux](docs/compatibilidade.md).

## Diagnóstico e limites

```bash
painel-l4260 --diagnostico
lpstat -v
lpstat -p -d
lpoptions -p NOME_DA_FILA -l
```

Substitua `NOME_DA_FILA` pelo nome mostrado no CUPS. Antes de compartilhar saídas de comandos, remova dados da rede, nomes pessoais e títulos dos trabalhos.

| Sintoma | O que verificar |
| --- | --- |
| Fila indisponível | Confira `systemctl status cups`, o cadastro da impressora e a conexão. Use Recarregar. |
| Sem resposta IPP | Ligue o equipamento e confira a rede. Em filas indiretas, selecione uma fila IPP com endereço direto. |
| Faltam controles de cor | Confira a fila selecionada. Filas IPP podem oferecer apenas o modo de cor. |
| Trabalho continua na fila | Consulte o estado antes de reenviar. Pausar atua nos trabalhos pendentes. Permissões do CUPS e o estado do trabalho podem impedir ações. |
| Prévia não abre | Confirme que `pdftoppm` está disponível pelo pacote `poppler-utils`. |
| Escala personalizada indisponível | Exporte uma cópia plana de PDFs com anotações ou formulários. Escalas maiores que 100% podem cortar conteúdo. |

O painel guarda perfis, layout, tema, seleção e histórico em `$XDG_DATA_HOME/painel-l4260/perfis.sqlite3`, com padrão em `~/.local/share/painel-l4260/`. Mantém até 500 eventos iniciados pelo aplicativo e apresenta os 100 mais recentes da fila. O registro de envio indica aceitação pelo CUPS. A conclusão física depende do equipamento.

## Arquitetura e desenvolvimento

A migração para MVC preserva a entrada `painel.py`, o módulo de impressão e o assistente originais. A interface usa Tkinter e ttk. Consultas de rede e chamadas de impressão rodam em segundo plano, com retorno à janela por uma fila de eventos.

```mermaid
flowchart LR
    V["painel.py e app/views"] --> C["app/controllers"]
    C --> M["app/models"]
    C --> R["app/repositories"]
    R --> B[(SQLite)]
    C --> I["impressora.py"]
    I --> D["app/drivers"]
    D --> P["CUPS • ESC/P-R e IPP"]
    V --> S["app/services • IPP e PDF"]
    V --> A["manutencao.py"]
```

```mermaid
sequenceDiagram
    participant U as Pessoa
    participant P as Painel
    participant C as CUPS
    U->>P: Escolhe teste e revisa PDF
    P->>U: Solicita confirmação
    alt Confirma
        P->>C: Consulta capacidades atuais
        P->>C: Envia o PDF com opções validadas
        C-->>P: Identificador do trabalho
        P-->>U: Atualiza fila e histórico
    else Cancela
        P-->>U: Mantém a prévia
    end
```

Para desenvolver, instale as dependências do ZIP, clone o repositório e trabalhe a partir de `develop`. O ramo `main` contém as versões estáveis. Os testes simulam as operações que usam papel ou tinta.

```bash
sudo apt install git dpkg-dev desktop-file-utils xvfb xauth
git clone https://github.com/p19091985/painel-l4260.git
cd painel-l4260
git switch develop
xvfb-run -a /usr/bin/python3 -m unittest discover -s tests -v
xvfb-run -a /usr/bin/python3 tests/interface.py
bash gerar-deb.sh
bash scripts/verificar-pacote.sh
bash scripts/gerar-zip.sh
```

O ZIP contém o último commit. O script de teste do DEB usa uma raiz temporária. Ele aceita como argumento opcional o caminho do DEB anterior para testar a atualização. As capturas podem ser reproduzidas com `xvfb-run -a -s "-screen 0 1300x1080x24" /usr/bin/python3 scripts/capturas.py`.

**Contribuições.** Relate a versão da distribuição, o driver e passos para reproduzir o problema. Use exemplos anônimos e testes simulados. Envie uma alteração por tema com commits convencionais em português. Preserve o PDF original e as confirmações das ações físicas.

**Próximos passos.** Validar medidas, duplex e cores em papel, testar outras EcoTank e Printer Applications, ampliar a matriz Debian e Mint e avaliar uma distribuição AppImage. Consulte o [histórico de versões](CHANGELOG.md).
