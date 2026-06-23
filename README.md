# Analisador Léxico e Sintático para C

Projeto completo em Python para análise léxica e sintática de um subconjunto da linguagem C. O analisador tokeniza o código-fonte, valida a estrutura sintática, reporta erros com linha/coluna e gera uma AST serializável em JSON.

## Funcionalidades

- Reconhecimento de palavras-chave: `int`, `float`, `char`, `void`, `if`, `else`, `for`, `while`, `return`.
- Identificadores de variáveis e funções.
- Literais inteiros, ponto flutuante, strings e caracteres.
- Operadores aritméticos, relacionais, lógicos e de atribuição composta.
- Delimitadores: parênteses, chaves, colchetes, vírgula e ponto e vírgula.
- Ignora comentários `//` e `/* ... */`.
- Parser para declarações, inicializações, funções, parâmetros, blocos, `if/else`, `for`, `while`, `return` e expressões.
- AST com dataclasses e exportação para JSON ou DOT.
- Testes automatizados com exemplos válidos e inválidos.

## Arquitetura

```text
.
├── examples/
│   ├── invalid/              # Códigos C com erros esperados
│   └── valid/                # Códigos C aceitos pelo parser
├── scripts/
│   └── demo.py               # Demonstra todos os exemplos
├── src/
│   └── c_analyzer/
│       ├── analyzer.py       # Orquestra lexer + parser
│       ├── ast_nodes.py      # Nós da AST
│       ├── cli.py            # Interface de linha de comando
│       ├── dot.py            # Exportação DOT para Graphviz
│       ├── errors.py         # Erros estruturados
│       ├── lexer.py          # Análise léxica
│       ├── parser.py         # Análise sintática
│       ├── serialization.py  # JSON/tabela
│       └── tokens.py         # Tipos de token
└── tests/                    # Suíte unittest
```

## Escolhas de Bibliotecas

- `re`: usado no lexer para reconhecer identificadores e literais numéricos de forma declarativa.
- `dataclasses`: modela tokens, erros e nós da AST com baixo boilerplate.
- `typing`: deixa contratos e retornos claros entre lexer, parser e CLI.
- `json`: serializa AST, tokens e erros para uma saída padronizada.
- `argparse` e `pathlib`: constroem uma CLI simples e portátil.
- `unittest`: permite executar os testes sem dependência externa.

O parser foi implementado manualmente com descida recursiva em vez de PLY/Lark. Essa escolha reduz dependências, facilita mensagens de erro customizadas em português e deixa explícita a gramática simplificada usada pelo projeto.

## Gramática Suportada

Resumo informal das principais produções:

```text
programa        -> declaração_externa* EOF
declaração_ext  -> tipo IDENT ("(" parâmetros? ")" bloco | declaração_variável_tail)
declaração_var  -> tipo declarador ("," declarador)* ";"
declarador      -> IDENT ("[" expressão? "]")? ("=" expressão)?
comando         -> bloco | declaração_var | if | for | while | return | expressão? ";"
if              -> "if" "(" expressão ")" comando ("else" comando)?
for             -> "for" "(" inicializador? ";" expressão? ";" expressão? ")" comando
while           -> "while" "(" expressão ")" comando
return          -> "return" expressão? ";"
expressão       -> atribuição
atribuição      -> lógica_or (("=" | "+=" | "-=" | "*=" | "/=" | "%=") atribuição)?
```

Não há suporte a pré-processador, ponteiros, `struct`, casts, `switch`, `do while` ou todos os detalhes da especificação C. A proposta é validar programas simples em C com uma gramática clara e extensível.

## Execução

Com Python 3.10+:

```bash
PYTHONPATH=src python -m c_analyzer.cli examples/valid/control_flow.c
```

Exibir somente tokens:

```bash
PYTHONPATH=src python -m c_analyzer.cli examples/valid/variables.c --tokens
```

Exibir somente AST:

```bash
PYTHONPATH=src python -m c_analyzer.cli examples/valid/functions.c --ast
```

Saída completa em JSON:

```bash
PYTHONPATH=src python -m c_analyzer.cli examples/valid/control_flow.c --json
```

Gerar arquivo DOT da AST:

```bash
PYTHONPATH=src python -m c_analyzer.cli examples/valid/control_flow.c --ast --dot ast.dot
dot -Tpng ast.dot -o ast.png
```

Rodar a demonstração de todos os exemplos:

```bash
python scripts/demo.py
```

Rodar testes:

```bash
PYTHONPATH=src python -m unittest discover -s tests -v
```

## Demonstração Rápida

Entrada:

```c
int main(void) {
    int value = 1 + 2;
    return value;
}
```

Tokens esperados, em formato resumido:

```text
TIPO        | VALOR | LINHA | COLUNA
------------+-------+-------+-------
INT         | int   | 1    | 1
IDENTIFIER  | main  | 1    | 5
LEFT_PAREN  | (     | 1    | 9
VOID        | void  | 1    | 10
RIGHT_PAREN | )     | 1    | 14
LEFT_BRACE  | {     | 1    | 16
INT         | int   | 2    | 5
IDENTIFIER  | value | 2    | 9
EQUAL       | =     | 2    | 15
INT_LITERAL | 1     | 2    | 17
PLUS        | +     | 2    | 19
INT_LITERAL | 2     | 2    | 21
SEMICOLON   | ;     | 2    | 22
RETURN      | return| 3    | 5
IDENTIFIER  | value | 3    | 12
SEMICOLON   | ;     | 3    | 17
RIGHT_BRACE | }     | 4    | 1
```

Trecho da AST:

```json
{
  "node_type": "Program",
  "declarations": [
    {
      "node_type": "FunctionDeclaration",
      "return_type": "int",
      "name": "main",
      "parameters": [],
      "body": {
        "node_type": "Block",
        "statements": [
          {
            "node_type": "VariableDeclaration",
            "type_specifier": "int"
          },
          {
            "node_type": "ReturnStatement"
          }
        ]
      }
    }
  ]
}
```

## Tratamento de Erros

Todos os erros possuem:

- tipo (`lexical` ou `syntax`);
- linha;
- coluna;
- descrição detalhada.

Exemplo de erro sintático:

```text
Erro sintático na linha 3, coluna 5: Esperado ';' ao final da declaração; encontrado 'return' (RETURN).
```

Exemplo de erro léxico:

```text
Erro léxico na linha 3, coluna 19: Caractere inválido: '@'
```
