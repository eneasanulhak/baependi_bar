# Feature Specification: App de Comandas — Bar Baependi

**Feature Branch**: `001-comandas-bar`

**Created**: 2026-12-01

**Status**: Draft

**Input**: User description: "App de comandas para o Bar Baependi: substituir a folha de papel e o caderno por um app de celular que abre comandas por nome do cliente, registra o consumo com poucos toques, gera o fechamento do dia e controla o fiado, reaproveitando a parte financeira do rhua_bar."

## Clarifications

### Session 2026-12-01

- Q: As formas de pagamento são uma lista fixa ou um cadastro editável pelo dono (como no rhua_bar, com Voucher e Sicoob)? → A: Cadastro editável pelo dono; dinheiro e fiado são formas especiais do sistema (FR-044 a FR-046).
- Q: O Baependi precisa de abertura e fechamento de caixa (troco inicial e conferência da gaveta, com sobra/falta) ou o resumo do dia basta? → A: Precisa de abertura e fechamento de caixa (FR-047 a FR-051).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Abrir comanda e lançar consumo (Priority: P1)

Com o bar cheio, o atendente (ou o dono) digita as primeiras letras do nome do cliente, escolhe-o na lista (ou cadastra na hora, só com o nome) e abre a comanda. A cada pedido, toca no produto e a quantidade sobe 1. Os dois celulares lançam ao mesmo tempo, e nenhum toque se perde.

**Why this priority**: É o que substitui a folha de quadrados. Sem isso o app não tem uso; com só isso, o bar já para de anotar no papel.

**Independent Test**: Com dois usuários logados em aparelhos diferentes, abrir comandas, lançar produtos em paralelo na mesma comanda e conferir que quantidades, subtotais e total batem com a soma de todos os toques.

**Acceptance Scenarios**:

1. **Given** o cliente "José" cadastrado, **When** o usuário digita "jose", **Then** "José" aparece na lista (sem diferenciar acentos e maiúsculas), com o telefone ao lado, se houver.
2. **Given** nenhum cliente com o texto digitado, **When** o usuário escolhe "+ Cadastrar 'texto'", **Then** o cliente é criado e a comanda dele é aberta, sem sair da tela.
3. **Given** um cliente com comanda aberta, **When** alguém tenta abrir outra para ele, **Then** o app avisa e oferece ir para a comanda existente; nenhuma segunda comanda é criada.
4. **Given** uma comanda com 2 cervejas, **When** o usuário toca de novo em cerveja, **Then** a mesma linha passa a 3, sem linha duplicada.
5. **Given** dois aparelhos tocando no mesmo produto da mesma comanda ao mesmo tempo, 10 vezes cada, **When** os toques terminam, **Then** a quantidade é exatamente 20.
6. **Given** um item com quantidade 1, **When** o usuário toca em "–", **Then** o item sai da comanda.
7. **Given** um produto que custava R$ 8,00 já lançado, **When** o dono muda o preço para R$ 9,00, **Then** a comanda existente continua cobrando R$ 8,00 por aquele item.
8. **Given** o usuário acabou de lançar um item, **When** toca em "Desfazer" no aviso que aparece por alguns segundos, **Then** aquele lançamento é revertido.

---

### User Story 2 - Fechar comanda com uma ou mais formas de pagamento (Priority: P1)

Na saída, o atendente abre a comanda, vê o total calculado, escolhe a forma de pagamento entre as cadastradas (por padrão dinheiro, Pix, débito, crédito ou fiado) e, se o cliente quiser, divide entre várias formas.

**Why this priority**: Sem fechar a comanda, não há venda registrada nem fechamento do dia.

**Independent Test**: Fechar uma comanda de R$ 50,00 com R$ 30,00 em Pix e R$ 20,00 em dinheiro e conferir que ela fica fechada, que os dois pagamentos ficam registrados e que não aceita mais itens.

**Acceptance Scenarios**:

1. **Given** uma comanda de R$ 50,00, **When** o usuário fecha com R$ 30,00 em Pix e R$ 20,00 em dinheiro, **Then** a comanda fica fechada com os dois pagamentos registrados.
2. **Given** uma comanda de R$ 50,00, **When** os pagamentos somam R$ 45,00, **Then** o fechamento é recusado com uma mensagem clara de quanto falta.
3. **Given** uma comanda fechada, **When** alguém tenta adicionar ou remover itens, **Then** a ação é recusada.
4. **Given** uma comanda fechada, **When** o dono a reabre, **Then** ela volta a aceitar itens, seus pagamentos são desfeitos e fica registrado quem reabriu e quando.
5. **Given** um atendente, **When** tenta reabrir uma comanda, **Then** a ação é recusada por falta de permissão.
6. **Given** que o dono cadastrou a forma "Voucher", **When** o usuário fecha uma comanda, **Then** "Voucher" aparece entre as opções; depois que o dono a desativa, ela some das opções mas continua nos pagamentos antigos.

---

### User Story 3 - Login e permissões por papel (Priority: P1)

Cada pessoa entra com seu usuário e senha e o celular mantém o acesso por semanas sem pedir login de novo. O atendente só opera comandas; o dono também gerencia cadastros, fiado, financeiro e relatórios.

**Why this priority**: Pré-requisito de segurança para qualquer uso real; sem ele, qualquer um com o endereço do sistema acessa o financeiro do bar.

**Independent Test**: Logar como atendente e tentar cada ação exclusiva do dono; todas devem ser recusadas pelo servidor, mesmo chamadas fora do app.

**Acceptance Scenarios**:

1. **Given** usuário e senha corretos, **When** a pessoa entra, **Then** o app abre na tela de comandas abertas e a sessão se renova sozinha enquanto estiver em uso.
2. **Given** 5 tentativas de login erradas em um minuto, **When** é feita a sexta, **Then** ela é bloqueada temporariamente.
3. **Given** um atendente logado, **When** ele tenta acessar clientes (edição), produtos (edição), usuários, fiados, relatórios ou reabertura, **Then** recebe recusa por falta de permissão e o menu dessas telas nem aparece para ele.
4. **Given** um usuário logado em um celular, **When** o dono desativa esse usuário ou troca a senha dele, **Then** a sessão daquele celular deixa de funcionar na próxima ação.
5. **Given** um usuário que saiu (logout), **When** alguém reutiliza a credencial antiga daquela sessão, **Then** o acesso é recusado.
6. **Given** um banco novo, **When** o responsável técnico roda o comando de criação do dono, **Then** o primeiro dono é criado com a senha que ele digitar; não há senha padrão no sistema.

---

### User Story 4 - Controle de fiado (Priority: P2)

Quando o cliente pendura a conta, a comanda é fechada (total ou parcialmente) como fiado e o valor vira saldo devedor. O dono vê quem deve quanto, o histórico de cada um e registra pagamentos parciais ou totais quando o cliente acerta.

**Why this priority**: Hoje o fiado vive no caderno e é a parte que mais dá dor de cabeça; mas o bar consegue operar alguns dias sem essa tela.

**Independent Test**: Fechar uma comanda de R$ 80,00 como fiado, registrar dois pagamentos de R$ 30,00 e R$ 50,00 em dias diferentes, e conferir que o saldo zera e que cada pagamento aparece no financeiro do dia em que foi recebido.

**Acceptance Scenarios**:

1. **Given** uma comanda de R$ 80,00 fechada como fiado, **When** o dono abre a tela de fiados, **Then** o cliente aparece com saldo de R$ 80,00.
2. **Given** um cliente devendo R$ 80,00, **When** o dono registra R$ 30,00 em Pix, **Then** o saldo passa a R$ 50,00 e os R$ 30,00 entram no resumo do dia do recebimento, não do dia do consumo.
3. **Given** uma comanda de R$ 60,00, **When** fechada com R$ 20,00 em dinheiro e R$ 40,00 fiado, **Then** só R$ 40,00 vão para o saldo devedor do cliente.
4. **Given** um cliente, **When** o dono abre o detalhe do fiado dele, **Then** vê as comandas penduradas e os pagamentos recebidos, com datas e valores.
5. **Given** um cliente devendo R$ 50,00, **When** o dono tenta registrar pagamento de R$ 70,00, **Then** a ação é recusada com a informação do saldo atual.

---

### User Story 5 - Resumo do dia (Priority: P2)

No começo do expediente, quem está no bar abre o caixa informando o troco na gaveta. No fim, conta o dinheiro e fecha o caixa; o app mostra se sobrou ou faltou. O dono abre o resumo do dia e vê quanto vendeu, quanto entrou em cada forma de pagamento, quanto foi pendurado, quanto de fiado foi recebido, o que saiu de cada produto e quais comandas ainda estão abertas. Substitui a passagem para o caderno.

**Why this priority**: Substitui o caderno; depende das comandas fechadas (US1–US2) e do fiado (US4) para ficar completo.

**Independent Test**: Lançar e fechar comandas antes e depois da meia-noite de um mesmo expediente e conferir que todas aparecem no resumo do dia em que o expediente começou. Abrir o caixa com R$ 100,00, receber R$ 50,00 em dinheiro, fechar informando R$ 145,00 e conferir que o app mostra falta de R$ 5,00.

**Acceptance Scenarios**:

1. **Given** comandas fechadas às 22h do dia 1º e à 1h do dia 2, com o dia operacional virando às 06:00, **When** o dono abre o resumo do dia 1º, **Then** as duas aparecem nele.
2. **Given** um dia com vendas em várias formas, **When** o dono abre o resumo, **Then** vê o total vendido, o total por forma de pagamento, o fiado lançado, o fiado recebido, a quantidade vendida por produto e a lista de comandas ainda abertas.
3. **Given** o horário de virada configurado para 05:00, **When** uma comanda é fechada às 05:30, **Then** ela entra no dia corrente, não no anterior.
4. **Given** caixa aberto com R$ 100,00 de troco e R$ 80,00 recebidos em dinheiro (comandas e fiado) no dia, **When** o usuário fecha o caixa informando R$ 185,00 contados, **Then** o app mostra esperado de R$ 180,00 e sobra de R$ 5,00.
5. **Given** um caixa já aberto no dia operacional, **When** alguém tenta abrir outro, **Then** a ação é recusada e o app leva ao caixa aberto.
6. **Given** o caixa do dia não foi aberto, **When** o atendente fecha uma comanda, **Then** a comanda é fechada normalmente e o app avisa que o caixa do dia não foi aberto.

---

### User Story 6 - Cadastros do dono (Priority: P3)

O dono mantém o cardápio (nome, preço, categoria, ativo), corrige nome e telefone dos clientes, desativa clientes e produtos que não usa mais e cria ou desativa usuários.

**Why this priority**: Os cadastros iniciais podem vir da carga de exemplo e da criação na hora da comanda; a manutenção pode esperar as primeiras semanas.

**Independent Test**: Criar um produto, alterar seu preço, desativá-lo e conferir que ele some da tela de adicionar mas continua visível em comandas antigas.

**Acceptance Scenarios**:

1. **Given** um produto já usado em comandas, **When** o dono o desativa, **Then** ele some da tela de adicionar e continua nas comandas antigas; não existe opção de apagá-lo.
2. **Given** um cliente com histórico, **When** o dono o desativa, **Then** ele some da busca e continua no histórico e no fiado.
3. **Given** o telefone "(35) 99999-0000" já cadastrado para um cliente, **When** alguém cadastra outro cliente com "35999990000", **Then** o cadastro é recusado por telefone duplicado.
4. **Given** dois clientes chamados "João", **When** alguém busca "joão", **Then** os dois aparecem, diferenciados pelo telefone.
5. **Given** a tela de adicionar produto, **When** ela abre, **Then** os produtos mais vendidos nos últimos 30 dias aparecem primeiro, e há busca por nome.

---

### Edge Cases

- Dois aparelhos tentam abrir comanda para o mesmo cliente ao mesmo tempo: só uma comanda é criada; o segundo é levado à comanda existente.
- Dois aparelhos tocam "–" no mesmo item com quantidade 1: o item é removido uma vez, sem quantidade negativa e sem erro para o usuário.
- Um aparelho tenta lançar item numa comanda que o outro acabou de fechar: a ação é recusada com a mensagem "comanda fechada" e a tela é atualizada.
- Fechar comanda sem nenhum item: recusado.
- Pagamento em dinheiro acima do total (cliente deu nota maior): o troco é calculado e mostrado; o valor registrado como recebido é o total da comanda.
- Pagamento com valor zero, negativo ou com mais de duas casas decimais: recusado.
- Fiado sem cliente identificado: não existe, pois toda comanda pertence a um cliente.
- Reabrir uma comanda fechada como fiado depois que o cliente já pagou parte do fiado: o saldo é recalculado; se o cliente ficar com crédito (pagou mais do que passa a dever), a reabertura é recusada até o dono resolver.
- Cliente desativado com comanda aberta: a comanda continua operável até ser fechada; ele só some da busca.
- Produto desativado que já está em uma comanda aberta: o item continua na comanda e pode ser incrementado ou decrementado; só não aparece para nova adição.
- Busca com menos de 2 caracteres: não busca.
- Telefone digitado com máscara, espaços ou traços: guardado só com os dígitos.
- Celular sem internet: mensagem clara de que não há conexão e nada é dado como lançado.
- Dono tenta desativar "dinheiro" ou "fiado": recusado.
- Dono cria forma de pagamento com nome igual ao de outra já existente (sem diferenciar maiúsculas e acentos): recusado.
- Comanda fechada ou fiado recebido em dinheiro depois do fechamento do caixa, no mesmo dia operacional: o pagamento é aceito e o caixa passa a mostrar que o esperado mudou desde a conferência; o dono pode reabrir e fechar de novo.
- Dia operacional que termina sem o caixa ter sido fechado: o caixa fica pendente e aparece para o dono como "não conferido" até ser fechado.
- Troco inicial ou valor contado negativo ou com mais de duas casas decimais: recusado.
- Sessão expirada no meio de um lançamento: renovada sem o usuário perceber; se a renovação falhar, volta ao login.

## Requirements *(mandatory)*

### Functional Requirements

**Comandas**

- **FR-001**: Usuários (dono e atendente) MUST poder abrir uma comanda escolhendo um cliente existente ou cadastrando um novo na mesma tela, só com nome e telefone opcional.
- **FR-002**: O sistema MUST permitir no máximo uma comanda aberta por cliente, inclusive sob tentativas simultâneas, e oferecer a comanda existente quando houver.
- **FR-003**: Cada toque em um produto MUST somar exatamente 1 unidade; se o produto já estiver na comanda, a mesma linha é incrementada.
- **FR-004**: Toques simultâneos de aparelhos diferentes MUST ser todos contabilizados, sem perda nem duplicação de linha.
- **FR-005**: Cada item MUST ter controles de +1 e –1; ao chegar a 0 o item é removido da comanda.
- **FR-006**: O preço unitário MUST ser fixado no item no momento em que o produto entra na comanda; mudanças posteriores de preço não afetam itens já lançados.
- **FR-007**: O sistema MUST entregar cada comanda com itens, quantidades, subtotais e total já calculados.
- **FR-008**: O sistema MUST registrar quem adicionou e quem removeu cada unidade, e quando.
- **FR-009**: O app MUST oferecer "Desfazer" por alguns segundos após cada adição.
- **FR-010**: A lista de comandas abertas MUST mostrar nome do cliente e total, e ser atualizada ao voltar à tela e ao puxar para atualizar.

**Fechamento e pagamentos**

- **FR-011**: Usuários MUST poder fechar uma comanda com uma ou mais formas de pagamento, escolhidas entre as formas ativas do cadastro de formas de pagamento (FR-044).
- **FR-012**: A soma dos pagamentos MUST ser igual ao total da comanda; o excedente em dinheiro é tratado como troco.
- **FR-013**: Comanda fechada MUST ficar bloqueada para edição.
- **FR-014**: Somente o dono MUST poder reabrir uma comanda fechada; a reabertura desfaz os pagamentos dela e registra quem reabriu e quando.

**Fiado**

- **FR-015**: A parte de uma comanda paga como fiado MUST virar saldo devedor do cliente.
- **FR-016**: O dono MUST ver a lista de clientes com saldo devedor e, para cada um, as comandas penduradas e os pagamentos recebidos.
- **FR-017**: O dono MUST poder registrar pagamentos parciais ou totais de fiado, em qualquer forma exceto fiado, sem ultrapassar o saldo.
- **FR-018**: Pagamentos de fiado MUST entrar no financeiro do dia operacional em que foram recebidos.

**Clientes**

- **FR-019**: O cadastro de cliente MUST ter nome (obrigatório), telefone (opcional), situação ativo/inativo e datas de criação e alteração.
- **FR-020**: A busca de clientes MUST começar a partir de 2 caracteres, encontrar qualquer parte do nome sem diferenciar maiúsculas, minúsculas e acentos, ignorar clientes inativos e retornar no máximo 15 resultados.
- **FR-021**: Os resultados MUST vir ordenados primeiro por quem começa com o termo e depois por frequência (comandas nos últimos 30 dias), mostrando telefone quando houver e marcando quem já tem comanda aberta (o toque leva direto a ela).
- **FR-022**: Sem resultados, o app MUST oferecer "+ Cadastrar 'texto digitado'".
- **FR-023**: Nomes podem se repetir; o telefone, quando informado, MUST ser único e guardado só com dígitos.
- **FR-024**: Clientes nunca MUST ser apagados, só desativados; só o dono edita ou desativa clientes.

**Produtos**

- **FR-025**: O produto MUST ter nome, preço, categoria e situação ativo/inativo; só o dono cria e altera produtos.
- **FR-026**: Produtos já usados nunca MUST ser apagados, só desativados; inativos não aparecem para adicionar, mas permanecem nas comandas antigas.
- **FR-027**: A tela de adicionar MUST mostrar primeiro os mais vendidos dos últimos 30 dias e permitir busca por nome.

**Acesso e segurança**

- **FR-028**: Todo o sistema MUST exigir login com usuário e senha, exceto a própria tela de login e a verificação de saúde do serviço.
- **FR-029**: Senhas MUST ser guardadas apenas de forma irreversível (hash), nunca em texto.
- **FR-030**: A sessão MUST se renovar automaticamente enquanto o aparelho estiver em uso, por até 30 dias sem novo login.
- **FR-031**: Sair (logout) MUST invalidar a sessão; desativar um usuário ou trocar a senha dele MUST invalidar todas as sessões desse usuário.
- **FR-032**: O sistema MUST limitar tentativas de login a 5 por minuto por origem e por usuário.
- **FR-033**: O primeiro dono MUST ser criado por um comando administrativo em que a senha é digitada; não pode existir senha padrão.
- **FR-034**: Existem dois papéis: **atendente** (ver comandas abertas, abrir comanda, buscar e criar cliente na abertura, adicionar/remover itens, fechar comanda, abrir e fechar o caixa) e **dono** (tudo do atendente, mais cadastros de clientes, produtos, usuários e formas de pagamento, fiado, financeiro, relatórios e reabertura).
- **FR-035**: As permissões MUST ser aplicadas no servidor; ações proibidas retornam recusa com o código "SEM_PERMISSAO", independentemente do que o app mostra.
- **FR-036**: O app MUST guardar as credenciais de sessão em armazenamento seguro do aparelho e permitir configurar o endereço do servidor.

**Financeiro e relatório do dia**

- **FR-037**: O dia operacional MUST começar no horário de virada configurável (padrão 06:00, horário de Brasília); tudo o que acontece antes desse horário pertence ao dia anterior.
- **FR-038**: O resumo do dia MUST mostrar: total vendido, total por forma de pagamento, fiado lançado no dia, fiado recebido no dia, quantidade vendida por produto e comandas ainda abertas e, quando houver, o caixa do dia (troco inicial, esperado, contado e sobra/falta).
- **FR-039**: O financeiro MUST reaproveitar as regras e cadastros da parte financeira do rhua_bar conforme a proposta aprovada na Fase 1, acrescido da abertura e do fechamento de caixa (FR-047 a FR-051), que o rhua_bar não tem.

**Formas de pagamento**

- **FR-044**: As formas de pagamento MUST ser um cadastro mantido pelo dono, com nome e situação ativo/inativo. A carga inicial traz dinheiro, Pix, cartão de débito, cartão de crédito e fiado; o dono pode criar outras (ex.: Voucher, Sicoob), renomeá-las e desativá-las.
- **FR-045**: "Dinheiro" e "fiado" MUST ser formas especiais do sistema: dinheiro calcula troco e entra na conferência do caixa; fiado vira saldo devedor e não vale para pagar fiado. Elas podem ser renomeadas, mas não desativadas.
- **FR-046**: Formas de pagamento já usadas nunca MUST ser apagadas, só desativadas; formas inativas não aparecem para novos pagamentos, mas permanecem nos pagamentos antigos e nos relatórios.

**Caixa**

- **FR-047**: Cada dia operacional MUST ter no máximo um caixa; abrir o caixa exige informar o troco inicial (valor em dinheiro na gaveta), que pode ser zero.
- **FR-048**: Fechar o caixa MUST exigir informar o valor em dinheiro contado na gaveta; o sistema calcula o esperado (troco inicial + dinheiro recebido em comandas e em pagamentos de fiado no dia operacional) e mostra a diferença como sobra (positiva) ou falta (negativa).
- **FR-049**: O caixa fechado MUST guardar o troco inicial, o esperado, o contado, a diferença, uma observação opcional e quem abriu e fechou, com os horários.
- **FR-050**: Lançar e fechar comandas MUST continuar possível com o caixa fechado ou ainda não aberto; o app avisa que o caixa do dia não foi aberto. O esperado é sempre recalculado a partir dos pagamentos do dia operacional, então pagamentos registrados antes da abertura também entram na conferência.
- **FR-051**: Abrir e fechar o caixa MUST ser permitido a dono e atendente; só o dono vê a sobra/falta dos dias anteriores e reabre um caixa fechado, o que registra quem reabriu e quando.

**Geral**

- **FR-040**: Valores em dinheiro MUST ser exatos ao centavo em todo o sistema, sem erro de arredondamento.
- **FR-041**: Datas e horas MUST ser exibidas no horário de Brasília.
- **FR-042**: Mensagens de erro MUST ser claras, em português, e trazer um código estável (ex.: "COMANDA_FECHADA").
- **FR-043**: Sem internet, o app MUST mostrar mensagem clara e não dar nenhuma ação como concluída.

### Key Entities

- **Usuário**: pessoa que usa o app; nome, login, papel (dono ou atendente), situação ativo/inativo.
- **Cliente**: quem consome; nome, telefone opcional e único, situação ativo/inativo. Tem comandas e um saldo de fiado.
- **Produto**: item do cardápio; nome, preço atual, categoria, ativo/inativo.
- **Comanda**: conta de um cliente; situação (aberta/fechada), quem abriu, quando abriu e fechou, dados de reabertura; tem itens e pagamentos.
- **Item da comanda**: produto e quantidade dentro de uma comanda, com o preço unitário fixado na entrada; no máximo um por produto em cada comanda.
- **Evento de item**: registro de cada +1/–1 em um item, com o usuário e o horário (auditoria).
- **Pagamento da comanda**: forma e valor usados para fechar uma comanda; uma comanda pode ter vários.
- **Pagamento de fiado**: valor recebido de um cliente para abater o saldo devedor, com forma, data e quem recebeu.
- **Forma de pagamento**: cadastro do dono com nome e situação ativo/inativo; carga inicial com dinheiro, Pix, débito, crédito e fiado. Dinheiro e fiado são especiais e não podem ser desativados; fiado não vale para pagamento de fiado.
- **Caixa**: conferência do dinheiro de um dia operacional; troco inicial, valor contado, esperado, diferença (sobra/falta), observação, quem abriu, fechou ou reabriu e quando.
- **Sessão revogada**: registro de sessões encerradas por logout, para que não possam ser reutilizadas.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Lançar um produto já existente numa comanda aberta leva no máximo 3 toques a partir da lista de comandas.
- **SC-002**: Abrir comanda para um cliente frequente leva menos de 10 segundos, incluindo a digitação de 2 a 3 letras.
- **SC-003**: Com dois aparelhos lançando ao mesmo tempo na mesma comanda, 100% dos toques são contabilizados.
- **SC-004**: O resumo do dia bate ao centavo com a soma das comandas fechadas e dos pagamentos de fiado recebidos no dia operacional.
- **SC-005**: O dono deixa de usar papel e caderno após a primeira semana de uso.
- **SC-006**: O saldo de fiado de qualquer cliente pode ser consultado em menos de 15 segundos.
- **SC-007**: Nenhuma ação exclusiva do dono é concluída com sessão de atendente, mesmo chamada fora do app.
- **SC-008**: A busca de cliente mostra resultados em menos de 1 segundo após a pessoa parar de digitar.

## Assumptions

- O bar tem duas pessoas usando o app (um dono e um atendente) em celulares Android com internet; não há computador.
- Fila offline (lançar sem internet e sincronizar depois) fica para uma versão futura.
- Instalação nos celulares é feita diretamente pelo arquivo do app, sem loja.
- Total vendido no resumo do dia inclui a parte paga como fiado; o "recebido" por forma de pagamento separa o fiado das demais formas.
- O dia de uma comanda é definido pelo momento do fechamento; o de um pagamento de fiado, pelo momento do recebimento.
- Comandas abertas não têm limite de duração; uma comanda aberta de um dia anterior aparece na lista de abertas até ser fechada.
- Reabrir uma comanda desfaz todos os seus pagamentos; ao fechar de novo, os pagamentos são informados novamente.
- Não há desconto, gorjeta ou taxa de serviço na v1.
- Sangria (retirada de dinheiro da gaveta durante o expediente) e reforço de troco ficam fora da v1; o caixa considera só o troco inicial e o dinheiro recebido.
- Carga inicial de exemplo (produtos) existe para facilitar o início; o dono real é criado pelo comando administrativo.
- O financeiro do rhua_bar será reaproveitado no que se aplica ao Baependi (formas de pagamento, faturamento diário por forma, relatórios); a abertura e o fechamento de caixa são novos no Baependi; controle de despesas, boletos e diárias de extras do rhua_bar fica fora do escopo.
