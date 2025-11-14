import os
import re
import sys
import json
import random
import datetime
from typing import List, Dict, Tuple, Any, Optional

# -------------------------
# Ajustes del usuario 
# -------------------------
# Ruta que donde debe guardarse por defecto el proyecto / reportes
PROJECT_DIR = r"D:\Archivos-Ian\Tareas 2025\Segundo Semestre\Lenguajes Formales y Autómatas\ProyectoFinal_IanPonce_1163524"
if not os.path.exists(PROJECT_DIR):
    try:
        os.makedirs(PROJECT_DIR, exist_ok=True)
    except Exception:
        # si no se puede crear, fallback al cwd
        PROJECT_DIR = os.getcwd()

#lark import
try:
    from lark import Lark, Transformer
    _HAS_LARK = True
except Exception:
    _HAS_LARK = False

# Graphviz
try:
    import graphviz
    _HAS_GRAPHVIZ = True
except Exception:
    _HAS_GRAPHVIZ = False

# Reportlab
try:
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Image, Spacer, PageBreak
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.lib.units import inch
    _HAS_REPORTLAB = True
except Exception:
    _HAS_REPORTLAB = False

# Tkinter 
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, simpledialog
from tkinter.scrolledtext import ScrolledText

# ---------------------------
# Helpers
# ---------------------------
def now_str():
    return datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

def pretty_production(lhs, rhs):
    return f"{lhs} -> {' '.join(rhs) if rhs else 'ε'}"

def is_epsilon_rhs(rhs: List[str]) -> bool:
    return rhs == []  

# ---------------------------
# Grammar y parser
# ---------------------------
class GrammarFormatError(Exception):
    pass

class Grammar:
    def __init__(self):
        self.nonterminals: set = set()
        self.terminals: set = set()
        self.productions: Dict[str, List[List[str]]] = {}
        self.start_symbol: Optional[str] = None

    def add_production(self, left: str, right: List[str]):
        self.productions.setdefault(left, []).append(right)
        # register left as a nonterminal token (whatever string the user put)
        self.nonterminals.add(left)

    def to_dict(self):
        return {
            "nonterminals": sorted(list(self.nonterminals)),
            "terminals": sorted(list(self.terminals)),
            "productions": {k: [' '.join(r) if r else 'ε' for r in v] for k, v in self.productions.items()},
            "start_symbol": self.start_symbol
        }

    def to_pretty_text(self):
        lines = []
        for k, vals in self.productions.items():
            parts = [' '.join(v) if v else 'ε' for v in vals]
            lines.append(f"{k} → {' | '.join(parts)}")
        return "\n".join(lines)

class GrammarParser:
    ARROW_PATTERN = r"(?:->|→)"

    def parse(self, text: str) -> Grammar:
        if not text or not text.strip():
            raise GrammarFormatError("Texto vacío")
        lines = self._clean_lines(text)
        grammar = Grammar()
        for lineno, line in enumerate(lines, start=1):
            left, rhs_list = self._parse_line(line, lineno)
            if grammar.start_symbol is None:
                grammar.start_symbol = left
            for rhs in rhs_list:
                tokens = self._tokenize_rhs(rhs)
                grammar.add_production(left, tokens)
        self._extract_terminals(grammar)
        return grammar

    def _clean_lines(self, text: str) -> List[str]:
        out = []
        for raw in text.splitlines():
            line = raw.strip()
            if not line:
                continue
            line = re.sub(r"//.*$", "", line)
            line = re.sub(r"#.*$", "", line)
            if line.strip():
                out.append(line.strip())
        return out

    def _parse_line(self, line: str, lineno: int) -> Tuple[str, List[str]]:
        m = re.match(rf"^\s*([A-Za-z_][A-Za-z0-9_]*)\s*{self.ARROW_PATTERN}\s*(.+)$", line)
        if not m:
            raise GrammarFormatError(f"Línea {lineno}: Formato inválido: {line}")
        left = m.group(1).strip()
        right_raw = m.group(2).strip()
        parts = [p.strip() for p in re.split(r"\s*\|\s*", right_raw) if p.strip() != ""]
        if not parts:
            raise GrammarFormatError(f"Línea {lineno}: No hay alternativas en RHS.")
        return left, parts

    def _tokenize_rhs(self, rhs: str) -> List[str]:
        rhs = rhs.strip()
        if rhs in ("ε", "eps", "epsilon", ""):
            return []
        if " " in rhs:
            toks = [t for t in rhs.split() if t != ""]
            return toks
        toks = re.findall(r"[A-Za-z_][A-Za-z0-9_]*|.", rhs)
        toks = [t for t in toks if t.strip() != ""]
        return toks

    def _extract_terminals(self, grammar: Grammar):
        rhs_symbols = set()
        for prods in grammar.productions.values():
            for rhs in prods:
                for s in rhs:
                    rhs_symbols.add(s)
        
        grammar.terminals = rhs_symbols - grammar.nonterminals

    
    def pretty_generate(self, type_id: int, n_nonterminals=3, n_terms=2) -> Tuple[str, Grammar]:
        g = self.generate_random_grammar(type_id, n_nonterminals=n_nonterminals, n_terms=n_terms)
        txt = g.to_pretty_text()
        return txt, g

    def generate_random_grammar(self, type_id: int, n_nonterminals=3, n_terms=2,
                                max_prod_per_nt=3, max_rhs_len=3, allow_epsilon=True) -> Grammar:
        if type_id not in (0,1,2,3):
            raise ValueError("type_id debe ser 0..3")
        grammar = Grammar()
        base_names = ["S","A","B","C","D","E","F"]
        nts = [base_names[i] + (str(i) if i>=len(base_names) else "") for i in range(n_nonterminals)]
        grammar.nonterminals = set(nts)
        grammar.start_symbol = nts[0]
        base_terms = ["a","b","c","d","e"]
        terms = [base_terms[i % len(base_terms)] for i in range(n_terms)]
        def sample_rhs(length):
            rhs=[]
            for _ in range(length):
                rhs.append(random.choice(terms + nts))
            return rhs
        for nt in nts:
            k = random.randint(1, max_prod_per_nt)
            for _ in range(k):
                if type_id == 3:
                    if random.random()<0.5:
                        rhs=[random.choice(terms)]
                    else:
                        rhs=[random.choice(terms), random.choice(nts)]
                    if allow_epsilon and nt==grammar.start_symbol and random.random()<0.1:
                        rhs=[]
                    grammar.add_production(nt, rhs)
                elif type_id == 2:
                    length=random.randint(1,max_rhs_len)
                    rhs=sample_rhs(length)
                    grammar.add_production(nt, rhs)
                    if allow_epsilon and nt==grammar.start_symbol and random.random()<0.1:
                        grammar.add_production(nt, [])
                elif type_id == 1:
                    
                    length=random.randint(1,max_rhs_len)
                    rhs=sample_rhs(max(1,length))
                    grammar.add_production(nt, rhs)
                else:
                    length=random.randint(0,max_rhs_len+2)
                    rhs=sample_rhs(length) if length>0 else []
                    grammar.add_production(nt, rhs)
        self._extract_terminals(grammar)
        return grammar

    def generate_random_derivation(self, grammar: Grammar, max_steps:int=20, prefer_leftmost:bool=True):
        if grammar.start_symbol is None:
            return None
        sent=[grammar.start_symbol]
        steps=[]
        def pick_prod(nt):
            prods = grammar.productions.get(nt,[])
            if not prods:
                return None
            return random.choice(prods)
        for _ in range(max_steps):
            idx=None
            if prefer_leftmost:
                for i,s in enumerate(sent):
                    if s in grammar.nonterminals:
                        idx=i; break
            else:
                for i in range(len(sent)-1,-1,-1):
                    if sent[i] in grammar.nonterminals:
                        idx=i; break
            if idx is None:
                break
            nt=sent[idx]
            prod=pick_prod(nt)
            if prod is None:
                steps.append({"action":"fail","reason":f"No productions for {nt}","sentential":' '.join(sent)})
                return {"derived_string":None,"steps":steps,"tree":None}
            before=sent.copy()
            sent = sent[:idx] + prod + sent[idx+1:]
            steps.append({"action":"expand","lhs":nt,"rhs":prod,"before":before,"after":sent.copy()})
        if any(s in grammar.nonterminals for s in sent):
            return {"derived_string":None,"steps":steps,"tree":None}
        derived=''.join(sent) if sent else ""
        tree = self._build_simple_tree_from_steps(grammar.start_symbol, steps)
        return {"derived_string":derived,"steps":steps,"tree":tree}

    def _build_simple_tree_from_steps(self, start_symbol:str, steps:List[Dict[str,Any]]):
        root={"label":start_symbol,"children":[]}
        current=[root]
        for s in steps:
            if s.get("action")!="expand": continue
            lhs=s["lhs"]; rhs=s["rhs"]
            idx=None
            for i,n in enumerate(current):
                if n["label"]==lhs and not n.get("expanded"):
                    idx=i; break
            if idx is None:
                # fallback
                idx=0
                n={"label":lhs,"children":[]}
                current.insert(idx,n)
            node=current[idx]; node["expanded"]=True
            children=[{"label":x,"children":[]} for x in rhs]
            node["children"]=children
            current = current[:idx] + children + current[idx+1:]
        return root

# ---------------------------
# Classifier
# ---------------------------
class GrammarClassifier:
    def classify(self, grammar: Grammar) -> Tuple[str, str]:
        """
        Return (type_string, explanation).
        Implementation robusta:
          - usa grammar.nonterminals y grammar.terminals (no asume símbolos de una letra).
          - por producción marca qué condiciones cumple/viola para Tipo3/Tipo2/Tipo1.
          - decisión final: Tipo3 > Tipo2 > Tipo1 > Tipo0.
        """
        if not grammar or not grammar.productions:
            return ("Desconocido", "Gramática vacía o nula.")

        is_type3_all = True
        is_type2_all = True
        is_type1_all = True

        explanations = []
        explanations.append("Inicio del análisis por Jerarquía de Chomsky.")
        explanations.append(f"Símbolo inicial: {grammar.start_symbol}")
        explanations.append(f"Nonterminals detectados: {sorted(list(grammar.nonterminals))}")
        explanations.append(f"Terminals detectados: {sorted(list(grammar.terminals))}")

        # helpers basados en el grammar
        def is_nonterminal(x: str) -> bool:
            return x in grammar.nonterminals

        def is_terminal(x: str) -> bool:
            return x in grammar.terminals

        for left, rights in grammar.productions.items():
            for rhs in rights:
                rhs_str = ' '.join(rhs) if rhs else 'ε'
                explanations.append(f"\nAnalizando producción: {left} → {rhs_str}")

                # --- Tipo 2 check:
                left_is_single_nt = (left in grammar.nonterminals)
                if left_is_single_nt:
                    explanations.append(f" - Lado izquierdo '{left}' es un único símbolo no-terminal -> cumple condición Tipo 2 (aparente).")
                else:
                    explanations.append(f" - Lado izquierdo '{left}' NO es un único símbolo no-terminal -> viola condición Tipo 2.")
                    is_type2_all = False

                # --- Tipo 3 (regular) check:
                p3_ok = False
                if not left_is_single_nt:
                    p3_ok = False
                else:
                    
                    if is_epsilon_rhs(rhs):
                        if left == grammar.start_symbol:
                            p3_ok = True
                            explanations.append("   - RHS es ε y la NT es símbolo inicial -> permitido para Tipo 3 (si se usa convención).")
                        else:
                            explanations.append("   - RHS es ε pero NT no es inicial -> no permitido para Tipo 3.")
                            p3_ok = False
                    elif len(rhs) == 1:
                        
                        if rhs[0] in grammar.terminals:
                            p3_ok = True
                            explanations.append("   - RHS tiene 1 símbolo terminal -> cumple forma A → a (Tipo 3).")
                        else:
                            explanations.append("   - RHS 1 símbolo pero no terminal -> no cumple Tipo 3.")
                    elif len(rhs) == 2:
                        
                        first, second = rhs[0], rhs[1]
                        
                        if first in grammar.terminals and second in grammar.nonterminals:
                            p3_ok = True
                            explanations.append("   - RHS tiene [terminal nonterminal] -> cumple forma A → aB (Tipo 3, right-linear).")
                        else:
                            explanations.append("   - RHS 2 símbolos pero no terminal+nonterminal -> no cumple Tipo 3.")
                    else:
                        explanations.append("   - RHS más larga que 2 símbolos -> no cumple Tipo 3.")
                        p3_ok = False

                if not p3_ok:
                    is_type3_all = False

                # --- Tipo 1 (context-sensitive) check:
                left_token_count = 1  
                rhs_token_count = len(rhs)
                if is_epsilon_rhs(rhs):
                    
                    explanations.append("   - RHS es ε -> en gramáticas sensibles al contexto (Tipo 1) ε no está permitido salvo casos especiales -> marcará como violación de Tipo 1, a menos que se trate del caso S->ε controlado.")
                    
                    is_type1_all = False
                else:
                    if rhs_token_count >= left_token_count:
                        explanations.append(f"   - |RHS| = {rhs_token_count} >= |LHS tokens| = {left_token_count} -> cumple condición de Tipo 1 para esta producción.")
                    else:
                        explanations.append(f"   - |RHS| = {rhs_token_count} < |LHS tokens| = {left_token_count} -> viola condición de Tipo 1.")
                        is_type1_all = False

        # Decide el tipo final
        explanations.append("\nDecisión final (más específica posible):")
        if is_type3_all:
            explanations.append("Todas las producciones cumplen la forma de Gramática Regular -> Tipo 3.")
            return ("Tipo 3 (Regular)", "\n".join(explanations))
        if is_type2_all:
            explanations.append("Todas las producciones tienen un único NT en el lado izquierdo -> Tipo 2 (Libre de Contexto).")
            return ("Tipo 2 (Libre de Contexto)", "\n".join(explanations))
        if is_type1_all:
            explanations.append("Todas las producciones cumplen |RHS| >= |LHS| -> Tipo 1 (Sensitivo al Contexto).")
            return ("Tipo 1 (Sensitivo al Contexto)", "\n".join(explanations))
        explanations.append("No cumple condiciones anteriores -> Tipo 0 (Recursivamente enumerable).")
        return ("Tipo 0 (Recursivamente enumerable)", "\n".join(explanations))

    # Analizador para JSON
    def analyze_automaton(self, txt:str) -> Tuple[str,str]:
        try:
            obj = json.loads(txt)
        except Exception as e:
            return ("Desconocido", f"JSON inválido: {e}")
        
        if isinstance(obj, dict):
            if obj.get("type","").lower() in ("dfa","afd"):
                return ("Tipo 3 (Regular)", "Autómata determinista finito detectado (AFD) => Tipo 3.")
            if obj.get("type","").lower() in ("nfa","afn"):
                return ("Tipo 3 (Regular - AFN)", "Autómata finito no determinista detectado => Tipo 3.")
            if obj.get("type","").lower() in ("pda","ap"):
                return ("Tipo 2 (Lenguaje Libre de Contexto)", "Autómata con pila detectado => Tipo 2 (GLC).")
            if obj.get("type","").lower() in ("tm","mt","turing"):
                return ("Tipo 0 (Recursivamente enumerable)", "Máquina de Turing detectada => Tipo 0.")
            
            if "stack" in json.dumps(obj).lower():
                return ("Tipo 2 (Probable AP)", "Se detectan elementos de pila en la descripción => Tipo 2 probable.")
            if "tape" in json.dumps(obj).lower() or "head" in json.dumps(obj).lower():
                return ("Tipo 0 (Probable MT)", "Se detectan elementos de cinta/cabezal => Tipo 0 probable.")
        return ("Desconocido", "No se pudo identificar el tipo de autómata con heurística simple.")

    # Conversiones
    def regex_to_nfa(self, regex:str) -> dict:
        
        return {"type":"nfa","regex":regex}
    def nfa_to_dfa(self, nfa:dict) -> dict:
        return {"type":"dfa","from":nfa.get("regex","")}
    def dfa_to_regular_grammar(self, dfa:dict) -> Grammar:
        g = Grammar()
        g.start_symbol = "S"
        g.add_production("S", ["a"]) 
        g.terminals = {"a"}
        g.nonterminals = {"S"}
        return g

# ---------------------------
# Visualizer (Graphviz)
# ---------------------------
class GrammarVisualizer:
    def export_grammar_graph(self, grammar:Grammar, output_path:str):
        
        fmt = os.path.splitext(output_path)[1].replace(".","") or "png"
        name = os.path.splitext(os.path.basename(output_path))[0]
        dot = graphviz.Digraph(name, format=fmt)
       
        for nt in sorted(grammar.nonterminals):
            dot.node(nt, nt, shape="circle", style="filled", fillcolor="#DDE5FF")
       
        idx=0
        for nt, rights in grammar.productions.items():
            for rhs in rights:
                label = " ".join(rhs) if rhs else "ε"
                node_id=f"r{idx}"
                dot.node(node_id, label, shape="box", style="filled", fillcolor="#F8F8F8")
                dot.edge(nt, node_id)
                idx+=1
        dot.render(output_path, cleanup=True)

    def export_derivation_tree(self, tree:Dict[str,Any], output_path:str):
        fmt = os.path.splitext(output_path)[1].replace(".","") or "png"
        name = os.path.splitext(os.path.basename(output_path))[0]
        dot = graphviz.Digraph(name, format=fmt)
        self._add_tree_node(dot, tree)
        dot.render(output_path, cleanup=True)

    def _add_tree_node(self, dot:graphviz.Digraph, node:Dict[str,Any]):
        nid = str(id(node))
        dot.node(nid, node["label"], shape="box", style="filled", fillcolor="#F8E8D0")
        for child in node.get("children",[]):
            cid=str(id(child))
            dot.node(cid, child["label"], shape="box", style="filled", fillcolor="#F8F8F8")
            dot.edge(nid,cid)
            self._add_tree_node(dot, child)

    def export_automaton(self, autom:dict, output_path:str):
        fmt = os.path.splitext(output_path)[1].replace(".","") or "png"
        name = os.path.splitext(os.path.basename(output_path))[0]
        dot = graphviz.Digraph(name, format=fmt)
        #formato simple de JSON
        states = autom.get("states", [])
        for s in states:
            dot.node(str(s), str(s), shape="circle", style="filled", fillcolor="#EAF8E6")
        for t in autom.get("transitions", []):
            fr = str(t.get("from")); to=str(t.get("to")); sym=str(t.get("symbol"))
            dot.edge(fr,to,label=sym)
        dot.render(output_path, cleanup=True)

    def tree_to_ascii(self, node:Dict[str,Any], indent:int=0)->str:
        s = "  "*indent + node["label"] + "\n"
        for c in node.get("children",[]):
            s += self.tree_to_ascii(c, indent+1)
        return s

# ---------------------------
# ModelConverter
# ---------------------------
class ModelConverter:
    def regular_grammar_to_dfa(self, grammar:Grammar) -> dict:
        
        return {"type":"dfa","states":["q0","q1"],"start":"q0","accept":["q1"],"transitions":[{"from":"q0","to":"q1","symbol":"a"}]}

# ---------------------------
# Analizador de Automata (JSON/text)
# ---------------------------
class AutomataAnalyzer:
    def parse_json_automaton(self, txt:str) -> dict:
        try:
            return json.loads(txt)
        except Exception:
            raise ValueError("JSON inválido")

# ---------------------------
# Chequeador de Equivalencias
# ---------------------------
class EquivalenceChecker:
    def __init__(self, parser:GrammarParser):
        self.parser = parser

    def compare(self, g1:Grammar, g2:Grammar, max_len:int=6) -> str:
        
        def gen(g):
            results=set()
            frontier={tuple([g.start_symbol])}
            for depth in range(max_len):
                new=set()
                for sent in frontier:
                    
                    if all(s not in g.nonterminals for s in sent):
                        results.add("".join(sent))
                        continue
                    
                    for i,sym in enumerate(sent):
                        if sym in g.nonterminals:
                            for prod in g.productions.get(sym,[]):
                                new_sent = sent[:i] + tuple(prod) + sent[i+1:]
                             
                                if len(new_sent) <= max_len + 3:
                                    new.add(new_sent)
                            break
                frontier = new
            
            for sent in frontier:
                if all(s not in g.nonterminals for s in sent):
                    results.add("".join(sent))
            return results

        s1 = gen(g1)
        s2 = gen(g2)
        only1 = s1 - s2
        only2 = s2 - s1

        out = []
        out.append(f"Comparación heurística hasta profundidad {max_len}")
        out.append(f"Cadenas generadas por Gramática 1 (muestra): {', '.join(sorted(list(s1))[:20]) or 'Ninguna'}")
        out.append(f"Cadenas generadas por Gramática 2 (muestra): {', '.join(sorted(list(s2))[:20]) or 'Ninguna'}")
        out.append("")
        out.append("Cadenas en G1 no en G2: " + (", ".join(sorted(only1)) if only1 else "Ninguna"))
        out.append("Cadenas en G2 no en G1: " + (", ".join(sorted(only2)) if only2 else "Ninguna"))
        if not only1 and not only2:
            out.append("Conclusión: Posible equivalencia (no se encontraron diferencias hasta la profundidad analizada).")
        else:
            out.append("Conclusión: No equivalentes (hasta la profundidad analizada).")
        out.append("Nota: Esta comparación es heurística; la equivalencia completa puede ser indecidible.")
        return "\n".join(out)

# ---------------------------
# Modo Tutor
# ---------------------------
class Tutor:
    def __init__(self, parser:GrammarParser, classifier:GrammarClassifier, automata_analyzer:AutomataAnalyzer, converter:ModelConverter, visualizer:GrammarVisualizer):
        self.parser = parser
        self.classifier = classifier
        self.automata_analyzer = automata_analyzer
        self.converter = converter
        self.visualizer = visualizer
        self.current: Optional[dict] = None
        self._score = 0
        self._attempts = 0
        self._last_feedback = ""

    def new_grammar_exercise(self) -> str:
        t=random.choice([0,1,2,3])
        g = self.parser.generate_random_grammar(t)
        self.current={"kind":"grammar","type":t,"content":g}
        txt = "Clasifica esta gramática (0..3):\n\n" + g.to_pretty_text()
        return txt

    def new_automaton_exercise(self) -> str:
        
        t=random.choice(["dfa","pda","tm"])
        if t=="dfa":
            autom={"type":"dfa","states":["q0","q1"],"start":"q0","accept":["q1"],"transitions":[{"from":"q0","to":"q1","symbol":"a"}]}
        elif t=="pda":
            autom={"type":"pda","states":["q0","q1"],"stack":"used","transitions":[]}
        else:
            autom={"type":"tm","tape":"used","states":["s0","s1"]}
        self.current={"kind":"automaton","type":t,"content":autom}
        return "Clasifica este autómata (¿Qué tipo de lenguaje reconoce?):\n\n" + json.dumps(autom, indent=2)

    def check_grammar_answer(self, ans:str)->str:
        self._attempts+=1
        if not self.current or self.current.get("kind")!="grammar":
            return "No hay ejercicio de gramática activo."
        correct=self.current.get("type")
        try:
            u=int(ans)
        except:
            self._last_feedback="Respuesta inválida; ingrese 0..3"
            return self._last_feedback
        if u==correct:
            self._score+=1
            self._last_feedback=f"Correcto. Era tipo {correct}. Explicación: {self._explain_why(self.current['content'], correct)}"
            return self._last_feedback
        else:
            self._last_feedback=f"Incorrecto. Correcto: {correct}. Explicación: {self._explain_why(self.current['content'], correct)}"
            return self._last_feedback

    def check_automaton_answer(self, ans:str)->str:
        self._attempts+=1
        if not self.current or self.current.get("kind")!="automaton":
            return "No hay ejercicio de autómata activo."
        correct = {"dfa":3,"pda":2,"tm":0}.get(self.current.get("type"), None)
        try:
            u=int(ans)
        except:
            self._last_feedback="Respuesta inválida; ingrese 0..3"
            return self._last_feedback
        if u==correct:
            self._score+=1
            self._last_feedback=f"Correcto. Era tipo {correct}."
            return self._last_feedback
        else:
            self._last_feedback=f"Incorrecto. Correcto: {correct}."
            return self._last_feedback

    def _explain_why(self, grammar:Grammar, type_id:int)->str:
        # Explicacion rápida
        if type_id==3:
            return "Forma regular: reglas A→a o A→aB (o A→ε en caso inicial)."
        if type_id==2:
            return "Un único NT a la izquierda en cada producción (GLC)."
        if type_id==1:
            return "Producciones con |RHS| >= |LHS| (sensitivo al contexto)."
        return "Libre: reglas arbitrarias (Tipo 0)."

    def last_feedback(self)->str:
        return self._last_feedback or "Sin feedback aún."

    def score_report(self)->str:
        return f"Puntuación: {self._score} / Intentos: {self._attempts}"

# ---------------------------
# Reportes PDF
# ---------------------------
class ReportGenerator:
    def __init__(self, visualizer:GrammarVisualizer, temp_dir:Optional[str]=None):
        if not _HAS_REPORTLAB:
            raise RuntimeError("reportlab no instalado. Instala reportlab para exportar PDF.")
        self.visualizer = visualizer
        # por defecto se guarda en la ruta del proyecto 
        self.temp_dir = temp_dir or PROJECT_DIR

    def _img(self, path):
        return Image(path, width=5.5*inch, height=4*inch)

    def create_pdf_report(self, path:str, grammar:Optional[Grammar], classification:Any, explanation:str,
                          derivation:Optional[dict], automaton:Optional[dict], extras:Optional[Dict[str,Any]]=None):
        """
        Crea un PDF con:
         - Fecha y hora
         - Gramática / Autómata
         - Tipo detectado
         - Justificación paso a paso
         - Diagrama (si aplica)
        Guarda imágenes temporales y el PDF en self.temp_dir (por defecto PROJECT_DIR).
        """
        extras = extras or {}
        # asegurar que path esté dentro de temp_dir si no es absoluto
        if not os.path.isabs(path):
            path = os.path.join(self.temp_dir, path)
        # crear carpeta si necesario
        os.makedirs(os.path.dirname(path), exist_ok=True)

        styles = getSampleStyleSheet()
        doc = SimpleDocTemplate(path)
        story=[]
        story.append(Paragraph("Proyecto Final - Chomsky Classifier AI", styles["Title"]))
        story.append(Paragraph("Hecho por: Ian Ponce - 1163524", styles["Normal"]))
        story.append(Paragraph(f"Fecha y hora: {now_str()}", styles["Normal"]))
        story.append(Spacer(1,12))

        if grammar:
            story.append(Paragraph("Gramática analizada:", styles["Heading2"]))
            story.append(Paragraph("<pre>" + grammar.to_pretty_text().replace("<","&lt;") + "</pre>", styles["Code"]))
            story.append(Spacer(1,8))
            
            try:
                gpath = os.path.join(self.temp_dir, "report_grammar.png")
                
                self.visualizer.export_grammar_graph(grammar, os.path.splitext(gpath)[0])
                if os.path.exists(gpath):
                    story.append(Paragraph("Diagrama de la gramática:", styles["Heading3"]))
                    story.append(self._img(gpath))
                    story.append(Spacer(1,8))
            except Exception:
                story.append(Paragraph("No se pudo generar el diagrama de la gramática.", styles["Normal"]))
                story.append(Spacer(1,6))

        if classification:
            story.append(Paragraph("Tipo detectado:", styles["Heading2"]))
            if isinstance(classification, (tuple,list)):
                story.append(Paragraph(str(classification[0]), styles["Normal"]))
            else:
                story.append(Paragraph(str(classification), styles["Normal"]))
            story.append(Spacer(1,8))

        if explanation:
            story.append(Paragraph("Justificación paso a paso:", styles["Heading2"]))
            for line in explanation.splitlines():
                story.append(Paragraph(line, styles["Normal"]))
            story.append(Spacer(1,8))

        if derivation:
            story.append(Paragraph("Derivación generada:", styles["Heading2"]))
            if derivation.get("derived_string") is not None:
                story.append(Paragraph(f"Cadena derivada: {derivation.get('derived_string')}", styles["Normal"]))
            story.append(Spacer(1,6))
            for step in derivation.get("steps", []):
                before = " ".join(step.get("before", []))
                after = " ".join(step.get("after", []))
                prod = f"{step.get('lhs')} -> {' '.join(step.get('rhs')) if step.get('rhs') else 'ε'}"
                story.append(Paragraph(f"{before} => {after}    ({prod})", styles["Normal"]))
            story.append(Spacer(1,6))
            if derivation.get("tree"):
                try:
                    tpath = os.path.join(self.temp_dir, "report_tree.png")
                    self.visualizer.export_derivation_tree(derivation["tree"], os.path.splitext(tpath)[0])
                    if os.path.exists(tpath):
                        story.append(Paragraph("Árbol de derivación:", styles["Heading3"]))
                        story.append(self._img(tpath))
                        story.append(Spacer(1,8))
                except Exception:
                    story.append(Paragraph("No se pudo generar árbol de derivación.", styles["Normal"]))

        if automaton:
            story.append(Paragraph("Autómata analizado:", styles["Heading2"]))
            try:
                autom_txt = json.dumps(automaton, indent=2, ensure_ascii=False)
                story.append(Paragraph("<pre>" + autom_txt.replace("<","&lt;") + "</pre>", styles["Code"]))
                story.append(Spacer(1,6))
            except Exception:
                story.append(Paragraph("Autómata (no formateable).", styles["Normal"]))
            try:
                apath = os.path.join(self.temp_dir, "report_automaton.png")
                self.visualizer.export_automaton(automaton, os.path.splitext(apath)[0])
                if os.path.exists(apath):
                    story.append(Paragraph("Diagrama del autómata:", styles["Heading3"]))
                    story.append(self._img(apath))
                    story.append(Spacer(1,8))
            except Exception:
                story.append(Paragraph("No se pudo generar diagrama del autómata.", styles["Normal"]))

        notes = extras.get("notes","")
        if notes:
            story.append(Paragraph("Observaciones:", styles["Heading2"]))
            story.append(Paragraph(notes, styles["Normal"]))

        doc.build(story)

    def bundle_exports(self, base:str, files:List[str], zip_path:str):
        import zipfile
        with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            for f in files:
                if os.path.exists(f):
                    zf.write(f, os.path.basename(f))
        return zip_path

# ---------------------------
# Interfaz gráfica
# ---------------------------
class MainApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Proyecto Final - Chomsky Classifier AI")
        self.root.geometry("1200x760")
        self.root.configure(bg="#F0F4F8")

        # Modulos
        self.parser = GrammarParser()
        self.classifier = GrammarClassifier()
        self.visualizer = GrammarVisualizer()
        self.converter = ModelConverter()
        self.automata_analyzer = AutomataAnalyzer()
        self.echecker = EquivalenceChecker(self.parser)
        self.tutor = Tutor(self.parser, self.classifier, self.automata_analyzer, self.converter, self.visualizer)
        self.reporter = ReportGenerator(self.visualizer, temp_dir=PROJECT_DIR)

        
        self.current_grammar: Optional[Grammar] = None
        self.current_derivation: Optional[dict] = None
        self.current_automaton: Optional[dict] = None

        self._build_style()
        self._build_layout()
        self._bind_shortcuts()

    def _build_style(self):
        style = ttk.Style(self.root)
        try:
            style.theme_use("clam")
        except Exception:
            pass
        style.configure(".", background="#F0F4F8")
        style.configure("TNotebook", background="#F0F4F8")
        style.configure("TNotebook.Tab", font=("Calibri",12), padding=(12,8), background="#E3E9F2")
        style.map("TNotebook.Tab", background=[("selected","#FFFFFF")])
        style.configure("TButton", font=("Calibri",11), padding=6, relief="flat")
        style.configure("Header.TLabel", font=("Calibri",22,"bold"), background="#F0F4F8", foreground="#12304a")
        style.configure("SubHeader.TLabel", font=("Calibri",12), background="#F0F4F8", foreground="#375070")

    def _build_layout(self):
        header = ttk.Frame(self.root)
        header.pack(fill="x", padx=14, pady=8)
        ttk.Label(header, text="Proyecto Final - Chomsky Classifier AI", style="Header.TLabel").pack(anchor="w")
        ttk.Label(header, text="Hecho por: Ian Ponce - 1163524", style="SubHeader.TLabel").pack(anchor="w")

        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill="both", expand=True, padx=12, pady=12)

        # tabs
        self.tab_grammar = ttk.Frame(self.notebook)
        self.tab_classify = ttk.Frame(self.notebook)
        self.tab_derivation = ttk.Frame(self.notebook)
        self.tab_visual = ttk.Frame(self.notebook)
        self.tab_convert = ttk.Frame(self.notebook)
        self.tab_compare = ttk.Frame(self.notebook)
        self.tab_tutor = ttk.Frame(self.notebook)
        self.tab_pdf = ttk.Frame(self.notebook)

        self.notebook.add(self.tab_grammar, text="Gramática")
        self.notebook.add(self.tab_classify, text="Clasificación")
        self.notebook.add(self.tab_derivation, text="Derivación")
        self.notebook.add(self.tab_visual, text="Visualización")
        self.notebook.add(self.tab_convert, text="Conversores")
        self.notebook.add(self.tab_compare, text="Comparador")
        self.notebook.add(self.tab_tutor, text="Tutor")
        self.notebook.add(self.tab_pdf, text="Reportes PDF")

        
        self._tab_grammar(); self._tab_classify(); self._tab_derivation(); self._tab_visual()
        self._tab_convert(); self._tab_compare(); self._tab_tutor(); self._tab_pdf()

    def _bind_shortcuts(self):
        self.root.bind("<Control-o>", lambda e: self.load_grammar_file())
        self.root.bind("<Control-s>", lambda e: self.save_grammar_file())

    # Tab: editor de gramatica
    def _tab_grammar(self):
        frame = self.tab_grammar
        top = ttk.Frame(frame)
        top.pack(fill="x", padx=8, pady=6)
        btns = ttk.Frame(top); btns.pack(side="left")
        ttk.Button(btns, text="Cargar (Ctrl+O)", command=self.load_grammar_file).grid(row=0,column=0,padx=6)
        ttk.Button(btns, text="Guardar (Ctrl+S)", command=self.save_grammar_file).grid(row=0,column=1,padx=6)
        ttk.Button(btns, text="Parsear", command=self.parse_current_grammar).grid(row=0,column=2,padx=6)
        ttk.Button(btns, text="Generar ejemplo", command=self.generate_example_grammar).grid(row=0,column=3,padx=6)
        self.txt_grammar = ScrolledText(frame, font=("Consolas",12))
        self.txt_grammar.pack(fill="both", expand=True, padx=8, pady=8)

    def load_grammar_file(self):
        p = filedialog.askopenfilename(initialdir=PROJECT_DIR, filetypes=[("Text","*.txt"),("All","*.*")])
        if not p: return
        with open(p,"r",encoding="utf-8") as f:
            self.txt_grammar.delete("1.0", tk.END); self.txt_grammar.insert(tk.END,f.read())
        messagebox.showinfo("Cargar","Archivo cargado en editor.")

    def save_grammar_file(self):
        p = filedialog.asksaveasfilename(initialdir=PROJECT_DIR, defaultextension=".txt")
        if not p: return
        with open(p,"w",encoding="utf-8") as f:
            f.write(self.txt_grammar.get("1.0", tk.END))
        messagebox.showinfo("Guardar","Archivo guardado.")

    def parse_current_grammar(self):
        txt = self.txt_grammar.get("1.0", tk.END).strip()
        if not txt:
            messagebox.showwarning("Aviso","El editor está vacío."); return
        try:
            g = self.parser.parse(txt)
            self.current_grammar = g
            messagebox.showinfo("Parseado","Gramática parseada correctamente.")
        except Exception as e:
            messagebox.showerror("Error parseo", str(e))

    def generate_example_grammar(self):
        t = simpledialog.askstring("Tipo","Ingrese tipo 0,1,2 o 3 (vacío = aleatorio):")
        if t and t.strip() in ("0","1","2","3"):
            tt=int(t.strip())
        else:
            tt=random.choice([0,1,2,3])
        txt,g = self.parser.pretty_generate(tt)
        self.txt_grammar.delete("1.0",tk.END); self.txt_grammar.insert(tk.END, txt)
        self.current_grammar = g
        messagebox.showinfo("Generada",f"Generada gramática tipo {tt}.")

    # Tab: classify
    def _tab_classify(self):
        frame = self.tab_classify
        top = ttk.Frame(frame); top.pack(fill="x", padx=8, pady=6)
        ttk.Button(top, text="Clasificar Gramática", command=self.do_classify).pack(side="left", padx=6)
        ttk.Button(top, text="Analizar Autómata (JSON)", command=self.load_and_analyze_automaton).pack(side="left", padx=6)
        self.txt_class = ScrolledText(frame, font=("Consolas",12)); self.txt_class.pack(fill="both",expand=True,padx=8,pady=8)

    def do_classify(self):
        if not self.current_grammar:
            messagebox.showwarning("Aviso","Cargue una gramática."); return
        t,trace = self.classifier.classify(self.current_grammar)
        out = f"Tipo detectado: {t}\n\nTrazado explicativo:\n{trace}"
        self.txt_class.delete("1.0", tk.END); self.txt_class.insert(tk.END, out)

    def load_and_analyze_automaton(self):
        p = filedialog.askopenfilename(initialdir=PROJECT_DIR, filetypes=[("JSON","*.json"),("All","*.*")])
        if not p: return
        with open(p,"r",encoding="utf-8") as f:
            txt=f.read()
        res=self.classifier.analyze_automaton(txt)
        out=f"Análisis autómata:\nTipo detectado: {res[0]}\nExplicación: {res[1]}"
        self.txt_class.delete("1.0",tk.END); self.txt_class.insert(tk.END,out)
        try:
            self.current_automaton = json.loads(txt)
        except:
            self.current_automaton = txt

    
    def _tab_derivation(self):
        frame = self.tab_derivation
        btns = ttk.Frame(frame); btns.pack(fill="x", padx=8, pady=6)
        ttk.Button(btns, text="Generar derivación aleatoria", command=self.generate_derivation).pack(side="left", padx=6)
        ttk.Button(btns, text="Exportar árbol (PNG/SVG)", command=self.export_current_tree).pack(side="left", padx=6)
        self.txt_deriv = ScrolledText(frame, font=("Consolas",12)); self.txt_deriv.pack(fill="both", expand=True, padx=8, pady=8)

    def generate_derivation(self):
        if not self.current_grammar:
            messagebox.showwarning("Aviso","Cargue una gramática primero."); return
        deriv = self.parser.generate_random_derivation(self.current_grammar)
        if not deriv:
            messagebox.showerror("Error","No se pudo generar derivación."); return
        self.current_derivation = deriv
        out=[]
        out.append("Cadena derivada: "+(deriv.get("derived_string") or ""))
        out.append("\nPasos:")
        for s in deriv.get("steps",[]):
            out.append(f"{' '.join(s.get('before',[]))} => {' '.join(s.get('after',[]))}    ({pretty_production(s.get('lhs'), s.get('rhs'))})")
        out.append("\nÁrbol ASCII:\n")
        out.append(self.visualizer.tree_to_ascii(deriv.get("tree")))
        self.txt_deriv.delete("1.0",tk.END); self.txt_deriv.insert(tk.END,"\n".join(out))

    def export_current_tree(self):
        if not self.current_derivation or not self.current_derivation.get("tree"):
            messagebox.showwarning("Aviso","Genere una derivación primero."); return
        p = filedialog.asksaveasfilename(initialdir=PROJECT_DIR, defaultextension=".png")
        if not p: return
        try:
            self.visualizer.export_derivation_tree(self.current_derivation["tree"], p)
            messagebox.showinfo("Exportado","Árbol exportado correctamente.")
        except Exception as e:
            messagebox.showerror("Error export", str(e))

    
    def _tab_visual(self):
        frame = self.tab_visual
        btns = ttk.Frame(frame); btns.pack(fill="x", padx=8, pady=6)
        ttk.Button(btns, text="Exportar Gramática (PNG/SVG)", command=self.export_grammar).pack(side="left", padx=6)
        ttk.Button(btns, text="Exportar Autómata (JSON→PNG)", command=self.export_automaton_file).pack(side="left", padx=6)
        ttk.Label(frame, text="Nota: Graphviz debe estar instalado para exportar imágenes.").pack(pady=6)

    def export_grammar(self):
        if not self.current_grammar:
            messagebox.showwarning("Aviso","No hay gramática cargada."); return
        p = filedialog.asksaveasfilename(initialdir=PROJECT_DIR, defaultextension=".png")
        if not p: return
        try:
            self.visualizer.export_grammar_graph(self.current_grammar, p)
            messagebox.showinfo("Exportado","Diagrama generado.")
        except Exception as e:
            messagebox.showerror("Error", str(e))

    def export_automaton_file(self):
        p = filedialog.askopenfilename(initialdir=PROJECT_DIR, filetypes=[("JSON","*.json"),("All","*.*")])
        if not p: return
        with open(p,"r",encoding="utf-8") as f:
            try:
                autom=json.load(f)
            except Exception as e:
                messagebox.showerror("Error","JSON inválido."); return
        out = filedialog.asksaveasfilename(initialdir=PROJECT_DIR, defaultextension=".png")
        if not out: return
        try:
            self.visualizer.export_automaton(autom, out)
            self.current_automaton = autom
            messagebox.showinfo("Exportado","Autómata exportado a imagen.")
        except Exception as e:
            messagebox.showerror("Error", str(e))

    # Tab: convertidores
    def _tab_convert(self):
        frame = self.tab_convert
        btns=ttk.Frame(frame); btns.pack(fill="x", padx=8, pady=6)
        ttk.Button(btns, text="Regex → AFD → Gramática", command=self.convert_regex_pipeline).pack(side="left", padx=6)
        ttk.Button(btns, text="Gramática Regular → AFD", command=self.convert_grammar_to_dfa).pack(side="left", padx=6)
        self.txt_convert = ScrolledText(frame, font=("Consolas",12)); self.txt_convert.pack(fill="both",expand=True,padx=8,pady=8)

    def convert_regex_pipeline(self):
        regex = simpledialog.askstring("Regex","Ingrese la expresión regular (básico):")
        if not regex: return
        try:
            nfa = self.classifier.regex_to_nfa(regex)
            dfa = self.classifier.nfa_to_dfa(nfa)
            g = self.classifier.dfa_to_regular_grammar(dfa)
            out = "AFD (JSON):\n" + json.dumps(dfa, indent=2) + "\n\nGramática regular generada:\n" + g.to_pretty_text()
            self.txt_convert.delete("1.0",tk.END); self.txt_convert.insert(tk.END,out)
        except Exception as e:
            messagebox.showerror("Error", str(e))

    def convert_grammar_to_dfa(self):
        if not self.current_grammar:
            messagebox.showwarning("Aviso","Cargue una gramática regular primero."); return
        try:
            dfa = self.converter.regular_grammar_to_dfa(self.current_grammar)
            self.txt_convert.delete("1.0",tk.END); self.txt_convert.insert(tk.END,json.dumps(dfa,indent=2))
        except Exception as e:
            messagebox.showerror("Error", str(e))

    # Tab: comparador
    def _tab_compare(self):
        frame = self.tab_compare
        btns=ttk.Frame(frame); btns.pack(fill="x", padx=8, pady=6)
        ttk.Button(btns, text="Cargar Gramática 1", command=lambda:self.load_compare_grammar(1)).pack(side="left", padx=6)
        ttk.Button(btns, text="Cargar Gramática 2", command=lambda:self.load_compare_grammar(2)).pack(side="left", padx=6)
        ttk.Button(btns, text="Comparar (heurístico)", command=self.run_compare).pack(side="left", padx=6)
        self.txt_compare = ScrolledText(frame, font=("Consolas",12)); self.txt_compare.pack(fill="both",expand=True,padx=8,pady=8)
        self.compare_g1=None; self.compare_g2=None

    def load_compare_grammar(self, idx:int):
        p=filedialog.askopenfilename(initialdir=PROJECT_DIR, filetypes=[("Text","*.txt"),("All","*.*")])
        if not p: return
        with open(p,"r",encoding="utf-8") as f:
            txt=f.read()
        try:
            g=self.parser.parse(txt)
        except Exception as e:
            messagebox.showerror("Error parseo",str(e)); return
        if idx==1:
            self.compare_g1=g; messagebox.showinfo("Cargado","Gramática 1 cargada.")
        else:
            self.compare_g2=g; messagebox.showinfo("Cargado","Gramática 2 cargada.")

    def run_compare(self):
        if not self.compare_g1 or not self.compare_g2:
            messagebox.showwarning("Aviso","Cargue ambas gramáticas."); return
        res=self.echecker.compare(self.compare_g1,self.compare_g2,max_len=6)
        self.txt_compare.delete("1.0",tk.END); self.txt_compare.insert(tk.END,res)

    # Tab: tutor
    def _tab_tutor(self):
        frame = self.tab_tutor
        btns=ttk.Frame(frame); btns.pack(fill="x", padx=8, pady=6)
        ttk.Button(btns, text="Nuevo ejercicio (Gramática)", command=self.tutor_new_grammar).pack(side="left", padx=6)
        ttk.Button(btns, text="Nuevo ejercicio (Autómata)", command=self.tutor_new_automaton).pack(side="left", padx=6)
        ttk.Button(btns, text="Ver último feedback", command=self.tutor_last_feedback).pack(side="left", padx=6)
        self.txt_tutor = ScrolledText(frame, font=("Consolas",12)); self.txt_tutor.pack(fill="both",expand=True,padx=8,pady=8)
        bottom = ttk.Frame(frame); bottom.pack(fill="x", padx=8, pady=6)
        ttk.Label(bottom, text="Tu respuesta (0-3):").pack(side="left", padx=6)
        self.entry_tutor = ttk.Entry(bottom); self.entry_tutor.pack(side="left", padx=6)
        ttk.Button(bottom, text="Enviar respuesta", command=self.tutor_submit).pack(side="left", padx=6)
        ttk.Button(bottom, text="Puntuación", command=self.tutor_score).pack(side="left", padx=6)

    def tutor_new_grammar(self):
        prompt = self.tutor.new_grammar_exercise()
        self.txt_tutor.delete("1.0",tk.END); self.txt_tutor.insert(tk.END,prompt)

    def tutor_new_automaton(self):
        prompt = self.tutor.new_automaton_exercise()
        self.txt_tutor.delete("1.0",tk.END); self.txt_tutor.insert(tk.END,prompt)

    def tutor_submit(self):
        ans=self.entry_tutor.get().strip()
        if not ans:
            messagebox.showwarning("Aviso","Ingrese una respuesta."); return
        cur=self.tutor.current
        if not cur:
            messagebox.showwarning("Aviso","No hay ejercicio activo."); return
        if cur["kind"]=="grammar":
            fb=self.tutor.check_grammar_answer(ans)
        else:
            fb=self.tutor.check_automaton_answer(ans)
        self.txt_tutor.delete("1.0",tk.END); self.txt_tutor.insert(tk.END,fb)
        self.entry_tutor.delete(0,tk.END)

    def tutor_last_feedback(self):
        fb=self.tutor.last_feedback(); self.txt_tutor.delete("1.0",tk.END); self.txt_tutor.insert(tk.END,fb)

    def tutor_score(self):
        sc=self.tutor.score_report(); messagebox.showinfo("Puntuación", sc)

    # Tab: PDF / reportes
    def _tab_pdf(self):
        frame = self.tab_pdf
        btns=ttk.Frame(frame); btns.pack(fill="x", padx=8, pady=6)
        ttk.Button(btns, text="Exportar Reporte PDF (Actual)", command=self.export_pdf_report).pack(side="left", padx=6)
        ttk.Button(btns, text="Exportar bundle (diagramas+pdf)", command=self.export_bundle).pack(side="left", padx=6)
        ttk.Label(frame, text="Genera reportes con clasificación, derivación y diagramas.").pack(pady=12)

    def export_pdf_report(self):
        if not self.current_grammar and not self.current_automaton:
            messagebox.showwarning("Aviso","Cargue una gramática o un autómata primero."); return
        # por defecto se guarda en PROJECT_DIR
        p = filedialog.asksaveasfilename(initialdir=PROJECT_DIR, defaultextension=".pdf")
        if not p: return
        classification = None; explanation=""
        if self.current_grammar:
            classification = self.classifier.classify(self.current_grammar)
            
            explanation = classification[1] if isinstance(classification, tuple) else ""
        elif self.current_automaton:
            
            analysis = self.classifier.analyze_automaton(json.dumps(self.current_automaton) if isinstance(self.current_automaton, dict) else str(self.current_automaton))
            classification = analysis[0]; explanation = analysis[1]
        extras={"notes": f"Exportado: {now_str()}"}
        try:
            self.reporter.create_pdf_report(p, self.current_grammar, classification, explanation, self.current_derivation, self.current_automaton, extras)
            messagebox.showinfo("PDF","Reporte creado correctamente.")
        except Exception as e:
            messagebox.showerror("Error PDF", str(e))

    def export_bundle(self):
        p = filedialog.asksaveasfilename(initialdir=PROJECT_DIR, defaultextension=".zip")
        if not p: return
        base=os.path.splitext(p)[0]
        files=[]
        if self.current_grammar:
            try:
                gp = base + "_G.png"
                self.visualizer.export_grammar_graph(self.current_grammar, gp)
                files.append(gp)
            except: pass
        if self.current_derivation and self.current_derivation.get("tree"):
            try:
                tp = base + "_T.png"
                self.visualizer.export_derivation_tree(self.current_derivation["tree"], tp)
                files.append(tp)
            except: pass
        pdfp = base + ".pdf"
        try:
            classification = self.classifier.classify(self.current_grammar) if self.current_grammar else None
            explanation = classification[1] if isinstance(classification, tuple) else ""
            self.reporter.create_pdf_report(pdfp, self.current_grammar, classification, explanation, self.current_derivation, self.current_automaton, {"notes":"Bundle export"})
            files.append(pdfp)
        except: pass
        zipr=self.reporter.bundle_exports(base, files, p)
        messagebox.showinfo("Bundle", f"Bundle creado: {zipr}")

# ---------------------------
# Main
# ---------------------------
def main():
    root = tk.Tk()
    app = MainApp(root)
    root.mainloop()

if __name__ == "__main__":
    main()
