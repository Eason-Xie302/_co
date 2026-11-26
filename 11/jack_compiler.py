import os
import re
import sys

KEYWORDS = {
    "class", "constructor", "function", "method", "field", "static", "var",
    "int", "char", "boolean", "void", "true", "false", "null", "this",
    "let", "do", "if", "else", "while", "return",
}

OP_MAP = {
    "+": "add",
    "-": "sub",
    "&": "and",
    "|": "or",
    "<": "lt",
    ">": "gt",
    "=": "eq",
}

SEGMENT_MAP = {
    "static": "static",
    "field": "this",
    "arg": "argument",
    "var": "local",
}

TOKEN_REGEX = re.compile(
    r'"[^"\n]*"|//[^\n]*|/\*[\s\S]*?\*/|[{}()\[\].,;+\-*/&|<>=~]|[0-9]+|[A-Za-z_][A-Za-z0-9_]*'
)


def tokenize(source):
    tokens = []
    for match in TOKEN_REGEX.finditer(source):
        text = match.group(0)
        if text.startswith("//") or text.startswith("/*"):
            continue
        elif text.startswith('"'):
            tokens.append(("stringConstant", text[1:-1]))
        elif text in KEYWORDS:
            tokens.append(("keyword", text))
        elif text[0].isdigit():
            tokens.append(("integerConstant", text))
        elif text[0].isalpha() or text[0] == "_":
            tokens.append(("identifier", text))
        else:
            tokens.append(("symbol", text))
    return tokens


class SymbolTable:
    def __init__(self):
        self.class_table = {}
        self.sub_table = {}
        self.counts = {"static": 0, "field": 0, "arg": 0, "var": 0}

    def start_subroutine(self):
        self.sub_table = {}
        self.counts["arg"] = 0
        self.counts["var"] = 0

    def define(self, name, var_type, kind):
        idx = self.counts[kind]
        self.counts[kind] += 1
        entry = (var_type, kind, idx)
        if kind in ("static", "field"):
            self.class_table[name] = entry
        else:
            self.sub_table[name] = entry

    def var_count(self, kind):
        return self.counts[kind]

    def lookup(self, name):
        if name in self.sub_table:
            return self.sub_table[name]
        return self.class_table.get(name)


class VMWriter:
    def __init__(self):
        self.lines = []

    def write_push(self, segment, index):
        self.lines.append(f"push {segment} {index}")

    def write_pop(self, segment, index):
        self.lines.append(f"pop {segment} {index}")

    def write_arithmetic(self, cmd):
        self.lines.append(cmd)

    def write_label(self, label):
        self.lines.append(f"label {label}")

    def write_goto(self, label):
        self.lines.append(f"goto {label}")

    def write_if(self, label):
        self.lines.append(f"if-goto {label}")

    def write_call(self, name, n_args):
        self.lines.append(f"call {name} {n_args}")

    def write_function(self, name, n_locals):
        self.lines.append(f"function {name} {n_locals}")

    def write_return(self):
        self.lines.append("return")


class CompilationEngine:
    def __init__(self, tokens):
        self.tokens = tokens
        self.pos = 0
        self.sym = SymbolTable()
        self.vm = VMWriter()
        self.class_name = ""
        self.label_id = 0

    def peek(self, offset=0):
        idx = self.pos + offset
        return self.tokens[idx] if idx < len(self.tokens) else (None, None)

    def advance(self):
        tok = self.tokens[self.pos]
        self.pos += 1
        return tok

    def eat(self, expected=None):
        tok_type, val = self.advance()
        if expected is not None and val != expected:
            raise SyntaxError(f"預期 '{expected}'，但讀到 '{val}'")
        return val

    def push_var(self, name):
        entry = self.sym.lookup(name)
        if not entry:
            raise NameError(f"未定義的變數: {name}")
        _, kind, idx = entry
        self.vm.write_push(SEGMENT_MAP[kind], idx)

    def pop_var(self, name):
        entry = self.sym.lookup(name)
        if not entry:
            raise NameError(f"未定義的變數: {name}")
        _, kind, idx = entry
        self.vm.write_pop(SEGMENT_MAP[kind], idx)

    def compile_class(self):
        self.eat("class")
        self.class_name = self.eat()
        self.eat("{")
        while self.peek()[1] in ("static", "field"):
            self.compile_class_var_dec()
        while self.peek()[1] in ("constructor", "function", "method"):
            self.compile_subroutine()
        self.eat("}")
        return self.vm.lines

    def compile_class_var_dec(self):
        kind = self.eat()
        var_type = self.eat()
        name = self.eat()
        self.sym.define(name, var_type, kind)
        while self.peek()[1] == ",":
            self.eat(",")
            self.sym.define(self.eat(), var_type, kind)
        self.eat(";")

    def compile_subroutine(self):
        self.sym.start_subroutine()
        sub_kind = self.eat()
        self.eat()  # return type
        sub_name = self.eat()

        if sub_kind == "method":
            self.sym.define("this", self.class_name, "arg")

        self.eat("(")
        self.compile_parameter_list()
        self.eat(")")

        self.eat("{")
        while self.peek()[1] == "var":
            self.compile_var_dec()

        n_locals = self.sym.var_count("var")
        self.vm.write_function(f"{self.class_name}.{sub_name}", n_locals)

        if sub_kind == "constructor":
            self.vm.write_push("constant", self.sym.var_count("field"))
            self.vm.write_call("Memory.alloc", 1)
            self.vm.write_pop("pointer", 0)
        elif sub_kind == "method":
            self.vm.write_push("argument", 0)
            self.vm.write_pop("pointer", 0)

        self.compile_statements()
        self.eat("}")

    def compile_parameter_list(self):
        if self.peek()[1] == ")":
            return
        var_type = self.eat()
        name = self.eat()
        self.sym.define(name, var_type, "arg")
        while self.peek()[1] == ",":
            self.eat(",")
            var_type = self.eat()
            name = self.eat()
            self.sym.define(name, var_type, "arg")

    def compile_var_dec(self):
        self.eat("var")
        var_type = self.eat()
        name = self.eat()
        self.sym.define(name, var_type, "var")
        while self.peek()[1] == ",":
            self.eat(",")
            self.sym.define(self.eat(), var_type, "var")
        self.eat(";")

    def compile_statements(self):
        while self.peek()[1] in ("let", "if", "while", "do", "return"):
            kw = self.peek()[1]
            if kw == "let":
                self.compile_let()
            elif kw == "if":
                self.compile_if()
            elif kw == "while":
                self.compile_while()
            elif kw == "do":
                self.compile_do()
            elif kw == "return":
                self.compile_return()

    def compile_let(self):
        self.eat("let")
        var_name = self.eat()
        is_array = False
        if self.peek()[1] == "[":
            is_array = True
            self.push_var(var_name)
            self.eat("[")
            self.compile_expression()
            self.eat("]")
            self.vm.write_arithmetic("add")

        self.eat("=")
        self.compile_expression()
        self.eat(";")

        if is_array:
            self.vm.write_pop("temp", 0)
            self.vm.write_pop("pointer", 1)
            self.vm.write_push("temp", 0)
            self.vm.write_pop("that", 0)
        else:
            self.pop_var(var_name)

    def compile_if(self):
        idx = self.label_id
        self.label_id += 1
        else_label = f"IF_FALSE_{idx}"
        end_label = f"IF_END_{idx}"

        self.eat("if")
        self.eat("(")
        self.compile_expression()
        self.eat(")")
        self.vm.write_arithmetic("not")
        self.vm.write_if(else_label)

        self.eat("{")
        self.compile_statements()
        self.eat("}")

        if self.peek()[1] == "else":
            self.vm.write_goto(end_label)
            self.vm.write_label(else_label)
            self.eat("else")
            self.eat("{")
            self.compile_statements()
            self.eat("}")
            self.vm.write_label(end_label)
        else:
            self.vm.write_label(else_label)

    def compile_while(self):
        idx = self.label_id
        self.label_id += 1
        exp_label = f"WHILE_EXP_{idx}"
        end_label = f"WHILE_END_{idx}"

        self.vm.write_label(exp_label)
        self.eat("while")
        self.eat("(")
        self.compile_expression()
        self.eat(")")
        self.vm.write_arithmetic("not")
        self.vm.write_if(end_label)

        self.eat("{")
        self.compile_statements()
        self.eat("}")
        self.vm.write_goto(exp_label)
        self.vm.write_label(end_label)

    def compile_do(self):
        self.eat("do")
        first_id = self.eat()
        self.compile_subroutine_call(first_id)
        self.eat(";")
        self.vm.write_pop("temp", 0)

    def compile_return(self):
        self.eat("return")
        if self.peek()[1] != ";":
            self.compile_expression()
        else:
            self.vm.write_push("constant", 0)
        self.eat(";")
        self.vm.write_return()

    def compile_expression(self):
        self.compile_term()
        while self.peek()[1] in ("+", "-", "*", "/", "&", "|", "<", ">", "="):
            op = self.eat()
            self.compile_term()
            if op == "*":
                self.vm.write_call("Math.multiply", 2)
            elif op == "/":
                self.vm.write_call("Math.divide", 2)
            else:
                self.vm.write_arithmetic(OP_MAP[op])

    def compile_term(self):
        tok_type, val = self.peek()
        if tok_type == "integerConstant":
            self.advance()
            self.vm.write_push("constant", int(val))
        elif tok_type == "stringConstant":
            self.advance()
            self.vm.write_push("constant", len(val))
            self.vm.write_call("String.new", 1)
            for ch in val:
                self.vm.write_push("constant", ord(ch))
                self.vm.write_call("String.appendChar", 2)
        elif tok_type == "keyword":
            self.advance()
            if val == "true":
                self.vm.write_push("constant", 0)
                self.vm.write_arithmetic("not")
            elif val in ("false", "null"):
                self.vm.write_push("constant", 0)
            elif val == "this":
                self.vm.write_push("pointer", 0)
        elif val == "(":
            self.eat("(")
            self.compile_expression()
            self.eat(")")
        elif val in ("-", "~"):
            self.advance()
            self.compile_term()
            self.vm.write_arithmetic("neg" if val == "-" else "not")
        elif tok_type == "identifier":
            name = self.eat()
            next_val = self.peek()[1]
            if next_val == "[":
                self.push_var(name)
                self.eat("[")
                self.compile_expression()
                self.eat("]")
                self.vm.write_arithmetic("add")
                self.vm.write_pop("pointer", 1)
                self.vm.write_push("that", 0)
            elif next_val in ("(", "."):
                self.compile_subroutine_call(name)
            else:
                self.push_var(name)

    def compile_subroutine_call(self, first_id):
        if self.peek()[1] == "(":
            self.vm.write_push("pointer", 0)
            self.eat("(")
            n_args = self.compile_expression_list() + 1
            self.eat(")")
            self.vm.write_call(f"{self.class_name}.{first_id}", n_args)
        else:
            self.eat(".")
            sub_name = self.eat()
            entry = self.sym.lookup(first_id)
            if entry:
                var_type, _, _ = entry
                self.push_var(first_id)
                call_name = f"{var_type}.{sub_name}"
                extra = 1
            else:
                call_name = f"{first_id}.{sub_name}"
                extra = 0
            self.eat("(")
            n_args = self.compile_expression_list() + extra
            self.eat(")")
            self.vm.write_call(call_name, n_args)

    def compile_expression_list(self):
        if self.peek()[1] == ")":
            return 0
        count = 1
        self.compile_expression()
        while self.peek()[1] == ",":
            self.eat(",")
            self.compile_expression()
            count += 1
        return count


def compile_file(filepath, base_dir=None):
    with open(filepath, "r", encoding="utf-8") as f:
        source = f.read()
    tokens = tokenize(source)
    engine = CompilationEngine(tokens)
    vm_lines = engine.compile_class()

    out_path = os.path.splitext(filepath)[0] + ".vm"
    with open(out_path, "w", encoding="utf-8") as f:
        f.write("\n".join(vm_lines) + "\n")

    display_in = os.path.relpath(filepath, base_dir) if base_dir else filepath
    display_out = os.path.relpath(out_path, base_dir) if base_dir else out_path
    print(f"已成功編譯: {display_in} -> {display_out}")


def compile_target(target, base_dir=None):
    target = target.rstrip("\\/")
    if not os.path.exists(target):
        print(f"找不到路徑: {target}")
        return
    if os.path.isdir(target):
        for root, _, files in os.walk(target):
            for fname in sorted(files):
                if fname.endswith(".jack"):
                    compile_file(os.path.join(root, fname), base_dir)
    elif target.endswith(".jack"):
        compile_file(target, base_dir)


def main():
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    if len(sys.argv) >= 2:
        for arg in sys.argv[1:]:
            compile_target(arg, base_dir)
        return

    # 無參數執行時，自動批次編譯 11 資料夾底下的所有 .jack 檔案
    chapter11_dir = os.path.dirname(os.path.abspath(__file__))
    compile_target(chapter11_dir, base_dir)


if __name__ == "__main__":
    main()