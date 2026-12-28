# Painel L4260 para Linux

Aplicativo independente em português para a Epson EcoTank L4260. Usa Python, Tkinter e o driver ESC/P-R da fila CUPS. O painel permite ajustar as preferências do usuário, imprimir PDFs e acessar a manutenção sem abrir o Wine.

![Tela principal do Painel L4260](docs/principal.png)

## Instalação no Linux Mint ou Ubuntu

Se você baixou o pacote, abra o arquivo no gerenciador de programas ou execute na pasta do download.

```bash
sudo apt install ./painel-l4260_1.1.0_all.deb
```

Procure **Painel L4260** no menu. Para executar a partir dos fontes, abra o terminal na pasta do projeto.

```bash
sudo apt install python3-tk cups-client printer-driver-escpr
/usr/bin/python3 painel.py
```

Execute o painel com a sua conta, sem sudo. Para explorar a interface com dados simulados, use `/usr/bin/python3 painel.py --demo`. Nesse modo, salvar, imprimir e iniciar a manutenção ficam desativados.

## Fila de impressão

A interface espera uma fila chamada `EPSON_L4260_ESCPR`. Confira as opções com `lpoptions -p EPSON_L4260_ESCPR -l`. A lista deve incluir MediaType, PageSize, Ink, Duplex, Brightness, Contrast e Saturation. Uma fila IPP Everywhere pode oferecer opções diferentes.

Se essa fila ainda não existir, abra a [administração do CUPS](http://localhost:631/admin), escolha a L4260, informe o nome da fila acima e selecione o driver **Epson Inkjet Printer Driver (ESC/P-R) for Linux** para a L4260. Clique em **Recarregar**. O aplicativo preserva as outras filas e a impressora padrão.

Em **Impressão e fila**, o Web Config usa o endereço de rede da fila local consultado com lpstat. O painel pede confirmação antes de abrir o endereço. O estado da fila indica a resposta do CUPS e não garante que a impressora esteja ligada.

## Impressão e ajustes

1. Coloque papel comum A4. Selecione qualidade alta, impressão colorida e somente frente. Comece com brilho, contraste e saturação em zero.
2. Na aba **Manutenção**, confira a miniatura da [página de teste A4](Teste_de_impressao_A4.pdf), use **Abrir PDF** para ampliar ou **Imprimir folha** para imprimir. O botão **Imprimir teste A4** também está disponível em todas as abas. O teste usa A4 comum, só frente, e preserva as preferências salvas. Se o papel selecionado for especial, usa qualidade normal para papel comum. A régua impressa deve medir 10 cm. A prévia é ilustrativa.
3. **Aplicar** salva as alterações na conta atual. **Reverter** descarta edições pendentes. Em **Impressão e fila**, use **Recuperar ajustes anteriores** e depois **Aplicar** para recuperar os valores anteriores à última gravação da sessão.
4. Para enviar um documento com os ajustes exibidos, use **Escolher PDF para imprimir**. O painel solicita confirmação antes de enviar todas as páginas. Confira a fila antes de reenviar se houver demora.

Os programas podem substituir as opções do usuário. Prefira somente frente para materiais fotográficos e formatos sem margens. Consulte o manual sobre combinações aceitas de papel e impressão frente e verso.

## Manutenção

![Manutenção da L4260](docs/manutencao.png)

Na aba **Manutenção**, escolha **Verificar jatos** ou **Limpar cabeçote**. O painel orienta a operação e abre o programa da Epson quando instalado. Selecione a L4260 e confirme a função correspondente na janela da Epson. Não há envio automático de comandos à impressora.

| Tarefa | Epson Printer Utility | Visor da L4260 |
| --- | --- | --- |
| Verificar jatos | Nozzle Check | Manutenção → Ver. bico |
| Limpar cabeçote | Head Cleaning | Manutenção → Limpeza cab. |

O Epson Printer Utility é um pacote opcional separado. No [centro de downloads](https://download-center.epson.com/search/?region=BR), procure L4260 e selecione Linux. Se disponível, instale a versão compatível com seu sistema. Para Intel ou AMD de 64 bits em Mint ou Ubuntu, escolha DEB amd64. Confira com `command -v epson-printer-utility`. O programa da Epson pode precisar do Qt 5. Se o utilitário não identificar o equipamento, use o visor da impressora.

Use papel comum e examine o padrão gerado pela própria impressora. O PDF A4 serve para avaliar a impressão geral. Se todas as linhas do padrão estiverem completas, dispense a limpeza. A limpeza consome tinta. Mantenha a unidade do scanner fechada e a impressora ligada durante o ciclo. Se três limpezas não resolverem, desligue a impressora e aguarde pelo menos 12 horas antes de verificar de novo.

- [Manual do utilitário para Linux](https://download.ebz.epson.net/man/linux/utility.html)
- [Verificação pelo visor da L4260](https://files.support.epson.com/docid/cpd5/cpd59902/source/troubleshooting/tasks/et2850_l4260/checking_product_et2850.html)
- [Orientação da Epson sobre a limpeza](https://files.support.epson.com/docid/cpd5/cpd59902/source/printers/source/ink_functions/tasks/et2850_l4260/cleaning_head_lcd_et2850.html)

## Desenvolvimento e testes

```bash
/usr/bin/python3 -m unittest discover -s tests -v
/usr/bin/python3 tests/interface.py
sudo apt install dpkg-dev desktop-file-utils
bash gerar-deb.sh
```

O teste de interface requer uma sessão gráfica ou Xvfb. Os testes simulam a fila e o utilitário, sem consumir papel ou tinta. A instalação na máquina de destino e o funcionamento físico devem ser conferidos com a impressora. O pacote será gerado em `dist/`.

Para remover o aplicativo instalado, use `sudo apt remove painel-l4260`. As preferências gravadas no CUPS permanecem na conta.
