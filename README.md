# Integrador Híbrido SOAP (XML) para REST (JSON) com Controle SQL

Automação em Python voltada para cenários corporativos onde sistemas legados/ERPs (como SAP, TOTVS ou portais fiscais) expõem dados via **SOAP/XML**, enquanto aplicações e painéis modernos consomem **REST/JSON**.

O robô consulta os registros no serviço SOAP, aplica regras de validação, garante idempotência em banco relacional (SQLite) para evitar envios duplicados, separa falhas de negócio de falhas técnicas e envia os dados tratados para uma API REST.

---

## Problema Real e Aplicação Corporativa

Em operações industriais e administrativas, é comum existir uma lacuna entre sistemas antigos (que entregam relatórios ou serviços em **SOAP/XML**) e ferramentas web recentes (que recebem dados em **REST/JSON**). Sem integração automatizada, analistas precisam extrair dados manualmente, validar preenchimentos e redigitar informações no sistema destino, gerando retrabalho e risco de duplicidade.

Este projeto implementa essa ponte automática de ponta a ponta. Como não é possível expor credenciais de ERPs reais em um repositório público, o robô consome uma **API SOAP pública real de países e moedas (`CountryInfoService`)** para simular o recebimento de cadastros corporativos/comércio exterior — aplicando a mesma arquitetura usada em integrações reais de notas fiscais (XML), tabelas de câmbio, fretes ou cadastros de fornecedores.

---

## Fluxograma do Processo (Antes vs. Depois)

```mermaid
flowchart TD
    subgraph Antes [Processo Manual - Antes]
        A1[Analista acessa portal ou XML legado] --> A2[Copia dados para planilha]
        A2 --> A3[Valida codigos e moedas manualmente]
        A3 --> A4[Cadastra um a um no sistema web]
        A4 --> A5[Risco de duplicidade e erro de digitacao]
    end

    subgraph Depois [Processo Automatizado - Depois]
        B1[Inicio do ciclo agendado] --> B2[Consulta API SOAP e faz parse XML]
        B2 --> B3{Ja processado com sucesso no SQL?}
        B3 -- Sim --> B4[Ignora item por idempotencia]
        B3 -- Nao --> B5[Valida regras de negocio]
        B5 -- Invalido --> B6[Registra ERRO_NEGOCIO no SQL e segue]
        B5 -- Valido --> B7[Envia JSON para API REST com retry]
        B7 -- Sucesso --> B8[Grava SUCESSO no SQL e log]
        B7 -- Falha apos 3 tentativas --> B9[Grava ERRO_SISTEMA no SQL e log]
    end
```

---

## Regras de Negócio e Tratamento de Exceções

1. **Idempotência (Anti-duplicidade):** Antes de processar qualquer registro, o robô consulta a tabela `registros_integracao`. Se o `codigo_iso` já estiver marcado como `SUCESSO`, o item é ignorado no ciclo atual.
2. **Validação de Campos Obrigatórios:**
   * Código ISO deve conter exatamente 2 caracteres alfabéticos.
   * Nome do país não pode ser vazio.
   * Código da moeda (`moeda_iso`) deve conter exatamente 3 caracteres.
3. **Classificação de Exceções:**

| Tipo de Exceção | Causa | Comportamento do Robô | Status no Banco |
| :--- | :--- | :--- | :--- |
| **Exceção de Negócio** (`ErroNegocioException`) | Dado inconsistente (ex: território sem moeda oficial ou ISO inválido) | Não executa *retry*, registra o motivo e segue para o próximo item da fila | `ERRO_NEGOCIO` |
| **Exceção de Sistema** (`ErroSistemaException`) | Timeout, queda de rede ou HTTP 429/5xx na API SOAP ou REST | Executa até 3 tentativas com intervalo progressivo antes de falhar o item | `ERRO_SISTEMA` |

---

## Ganho Operacional Estimado

* **Tempo de execução manual estimado:** ~40 minutos para conferência, conversão de XML e cadastro manual de um lote de registros.
* **Tempo com a automação:** ~10 a 15 segundos por lote, com execução autônoma (*unattended*).
* **Confiabilidade:** Eliminação de erros manuais de digitação, prevenção de cadastros duplicados via chave única em SQL e rastreabilidade completa em `dados/controle.db` e `logs/execucao.log`.

---

## Estrutura do Projeto

* `main.py` — Orquestrador do ciclo de execução e geração de logs.
* `soap_client.py` — Cliente SOAP/XML com tratamento de *namespace* e *retry*.
* `rest_client.py` — Cliente REST/JSON com *retry* para falhas transientes.
* `regras.py` — Exceções customizadas e regras de validação/transformação.
* `banco.py` — Persistência de idempotência e histórico de execuções em SQLite.
* `config.py` — Configurações e variáveis de ambiente.
* `tests/test_regras.py` — Testes unitários do parser XML e regras de negócio.

---

## Como Executar

1. Instale as dependências:
```bash
pip install -r requirements.txt
```

2. Execute o robô (por padrão processa um lote de 15 registros para teste rápido; use `--limite 0` para processar todos):
```bash
python main.py --limite 15
```

3. Execute os testes unitários:
```bash
python -m unittest discover -s tests -v
```
