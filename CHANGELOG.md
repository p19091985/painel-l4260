# Histórico de versões

## [1.4.0](https://github.com/p19091985/painel-l4260/releases/tag/v1.4.0) — 29 de dezembro de 2026

- Opção **Econômica (painel)** para PDFs em A4 comum na aba Principal e no assistente de gramatura.
- Clareamento vetorial em cópia temporária, com prévia ilustrativa e qualidade Normal no driver. Os testes de impressão preservam a tonalidade original.
- Distinção entre o modo do painel e a opção de rascunho anunciada pelo CUPS em filas IPP.
- Perfis anteriores seguem disponíveis com o clareamento desligado. Novos testes verificam o PDF e os parâmetros enviados ao CUPS.

## [1.3.0](https://github.com/p19091985/painel-l4260/releases/tag/v1.3.0) — 28 de dezembro de 2026

- Assistente de gramatura na aba Principal com prévia de formato, qualidade e impressão frente e verso.
- Verificação dos limites de papel comum e envelopes nº 10 e confirmação do acabamento para papéis especiais.
- Gramatura opcional salva localmente por fila e tipo de papel, com suporte a perfis anteriores e exportação em JSON.
- Testes do assistente, das opções ESC/P-R e IPP e da preservação dos comandos de impressão.

## [1.2.0](https://github.com/p19091985/painel-l4260/releases/tag/v1.2.0) — 28 de dezembro de 2026

- Descoberta de filas CUPS com prioridade para ESC/P-R, tradução de opções IPP e verificação das restrições do driver.
- Temas claro e escuro, orientação, cópias, páginas por folha, dimensionamento e atalhos para perfis.
- Nove perfis iniciais, intercâmbio em JSON, histórico local e restauração dos ajustes anteriores por fila.
- Estado do equipamento, suprimentos, firmware e alertas via IPP conforme disponibilidade. Guias de manutenção ampliados.
- Aba com o PDF A4 original e 15 testes vetoriais adicionais, prévia, exportação e confirmação antes de imprimir.
- Gerenciamento de trabalhos, diagnóstico local, pacote DEB atualizado, ZIP e testes no GitHub Actions.

## [1.1.0](https://github.com/p19091985/painel-l4260/releases/tag/v1.1.0)

- Painel inicial de preferências ESC/P-R com impressão de PDFs, ajustes de cor, modo de demonstração e manutenção assistida.
- Integração do PDF A4 à aba de manutenção, testes de interface e gerador de DEB.

Os dois commits dessa versão foram importados do bundle original. Na cópia pública, duas constantes de teste de rede foram trocadas por endereços de documentação. Isso muda os identificadores dos commits e preserva o comportamento do aplicativo. O PDF e o instalador 1.1.0 permanecem idênticos aos arquivos de origem.
