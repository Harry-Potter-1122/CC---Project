class Item:
    def __init__(self, lhs, rhs, dot_pos):
        self.lhs = lhs
        self.rhs = rhs
        self.dot_pos = dot_pos

    def __repr__(self):
        rhs_with_dot = self.rhs[:self.dot_pos] + ['.'] + self.rhs[self.dot_pos:]
        return f"{self.lhs} -> {' '.join(rhs_with_dot)}"

    def __eq__(self, other):
        return (self.lhs, tuple(self.rhs), self.dot_pos) == (other.lhs, tuple(other.rhs), other.dot_pos)

    def __hash__(self):
        return hash((self.lhs, tuple(self.rhs), self.dot_pos))

    def is_complete(self):
        return self.dot_pos >= len(self.rhs)

    def next_symbol(self):
        if self.dot_pos < len(self.rhs):
            return self.rhs[self.dot_pos]
        return None

class Grammar:
    def __init__(self, grammar_text=None):
        if grammar_text is None:
            # Default grammar for testing
            grammar_text = "E -> E + T | T\nT -> T * F | F\nF -> ( E ) | id"
        
        self.productions = {}
        self.terminals = set()
        self.non_terminals = set()
        
        lines = grammar_text.strip().split('\n')
        for line in lines:
            if '->' in line:
                lhs, rhs = line.split('->')
                lhs = lhs.strip()
                self.non_terminals.add(lhs)
                alternatives = rhs.split('|')
                self.productions[lhs] = []
                for alt in alternatives:
                    prod = alt.strip().split()
                    self.productions[lhs].append(prod)
                    for sym in prod:
                        if sym[0].isupper() and sym.isalpha():
                            self.non_terminals.add(sym)
                        else:
                            self.terminals.add(sym)
        
        self.terminals = sorted(list(self.terminals))
        self.non_terminals = sorted(list(self.non_terminals))
        self.start = self.non_terminals[0] if self.non_terminals else 'S'
        self.augmented_start = self.start + "'"
        self.productions[self.augmented_start] = [[self.start]]
        if '$' not in self.terminals:
            self.terminals.append('$')

    def get_productions(self, nt):
        return self.productions.get(nt, [])

    def compute_first(self):
        first = {nt: set() for nt in self.non_terminals}
        first[self.augmented_start] = set()  # Add augmented start
        for t in self.terminals:
            first[t] = {t}
        
        changed = True
        while changed:
            changed = False
            all_nts = self.non_terminals + [self.augmented_start]
            for nt in all_nts:
                if nt not in self.productions:
                    continue
                for prod in self.productions[nt]:
                    if not prod:
                        continue
                    first_sym = prod[0]
                    if first_sym in self.terminals:
                        if first_sym not in first[nt]:
                            first[nt].add(first_sym)
                            changed = True
                    else:  # non-terminal
                        if first_sym in first:
                            for sym in first[first_sym]:
                                if sym not in first[nt]:
                                    first[nt].add(sym)
                                    changed = True
                        # if epsilon in first[first_sym], continue to next
                        if first_sym in first and 'ε' in first[first_sym]:
                            # handle epsilon, but in this grammar no epsilon
                            pass
        return first

    def compute_follow(self, first):
        follow = {nt: set() for nt in self.non_terminals}
        follow[self.augmented_start] = set()  # Add augmented start
        follow[self.start].add('$')
        
        changed = True
        while changed:
            changed = False
            all_nts = self.non_terminals + [self.augmented_start]
            for nt in all_nts:
                if nt not in self.productions:
                    continue
                for prod in self.productions[nt]:
                    for i, sym in enumerate(prod):
                        if sym in self.non_terminals or sym == self.augmented_start:
                            # add first of remaining
                            remaining = prod[i+1:]
                            if remaining:
                                first_rem = self.first_of_sequence(remaining, first)
                                for s in first_rem:
                                    if s != 'ε' and s not in follow[sym]:
                                        follow[sym].add(s)
                                        changed = True
                                if 'ε' in first_rem:
                                    for s in follow[nt]:
                                        if s not in follow[sym]:
                                            follow[sym].add(s)
                                            changed = True
                            else:
                                for s in follow[nt]:
                                    if s not in follow[sym]:
                                        follow[sym].add(s)
                                        changed = True
        return follow

    def first_of_sequence(self, seq, first):
        if not seq:
            return {'ε'}
        res = set()
        for sym in seq:
            if sym in self.terminals:
                res.add(sym)
                break
            else:
                if sym in first:
                    res.update(first[sym] - {'ε'})
                    if 'ε' not in first[sym]:
                        break
                else:
                    break
        else:
            res.add('ε')
        return res

    def closure(self, items, first):
        closure_set = set(items)
        changed = True
        while changed:
            changed = False
            new_items = set()
            for item in closure_set:
                next_sym = item.next_symbol()
                if next_sym and (next_sym in self.non_terminals or next_sym == self.augmented_start):
                    if next_sym in self.productions:
                        for prod in self.productions[next_sym]:
                            new_item = Item(next_sym, prod, 0)
                            if new_item not in closure_set:
                                new_items.add(new_item)
                                changed = True
            closure_set.update(new_items)
        return closure_set

    def goto(self, items, symbol, first):
        goto_items = set()
        for item in items:
            if item.next_symbol() == symbol:
                new_item = Item(item.lhs, item.rhs, item.dot_pos + 1)
                goto_items.add(new_item)
        if goto_items:
            return self.closure(goto_items, first)
        return set()

    def build_lr0_automaton(self, first):
        start_item = Item(self.augmented_start, self.productions[self.augmented_start][0], 0)
        start_state = self.closure({start_item}, first)
        states = [start_state]
        transitions = {}
        state_map = {frozenset(start_state): 0}
        
        queue = [start_state]
        while queue:
            current = queue.pop(0)
            current_idx = state_map[frozenset(current)]
            symbols = set()
            for item in current:
                next_sym = item.next_symbol()
                if next_sym:
                    symbols.add(next_sym)
            
            for sym in symbols:
                goto_state = self.goto(current, sym, first)
                if goto_state:
                    goto_frozen = frozenset(goto_state)
                    if goto_frozen not in state_map:
                        state_map[goto_frozen] = len(states)
                        states.append(goto_state)
                        queue.append(goto_state)
                    goto_idx = state_map[goto_frozen]
                    transitions[(current_idx, sym)] = goto_idx
        return states, transitions, state_map

    def build_slr1_table(self, states, transitions, state_map, follow):
        action = {}
        goto_table = {}
        productions_list = []
        prod_num = 0
        for nt in self.non_terminals + [self.augmented_start]:
            for prod in self.productions[nt]:
                productions_list.append((nt, prod, prod_num))
                prod_num += 1
        
        for state_idx, state in enumerate(states):
            for item in state:
                if item.is_complete():
                    if item.lhs == self.augmented_start:
                        action[(state_idx, '$')] = ('accept', None)
                    else:
                        if item.lhs in follow:
                            for term in follow[item.lhs]:
                                prod_num = None
                                for lhs, rhs, num in productions_list:
                                    if lhs == item.lhs and rhs == item.rhs:
                                        prod_num = num
                                        break
                                action[(state_idx, term)] = ('reduce', prod_num)
                else:
                    next_sym = item.next_symbol()
                    if next_sym in self.terminals:
                        if (state_idx, next_sym) in transitions:
                            goto_state = transitions[(state_idx, next_sym)]
                            action[(state_idx, next_sym)] = ('shift', goto_state)
                    elif next_sym in self.non_terminals or next_sym == self.augmented_start:
                        if (state_idx, next_sym) in transitions:
                            goto_state = transitions[(state_idx, next_sym)]
                            goto_table[(state_idx, next_sym)] = goto_state
        
        return action, goto_table, productions_list

    def parse(self, input_string, action, goto_table, productions_list):
        stack = [0]
        input_tokens = input_string.split() + ['$']
        index = 0
        steps = []
        while True:
            state = stack[-1]
            token = input_tokens[index]
            steps.append(f"Stack: {stack}, Input: {input_tokens[index:]}, Action: ")
            if (state, token) not in action:
                steps.append(f"Error: No action for state {state} and token {token}")
                return False, steps
            act, val = action[(state, token)]
            if act == 'shift':
                stack.append(val)
                index += 1
                steps[-1] += f"Shift {val}"
            elif act == 'reduce':
                lhs, rhs, _ = productions_list[val]
                for _ in rhs:
                    stack.pop()
                state = stack[-1]
                stack.append(goto_table[(state, lhs)])
                steps[-1] += f"Reduce {lhs} -> {' '.join(rhs)}"
            elif act == 'accept':
                steps[-1] += "Accept"
                return True, steps
            else:
                steps.append("Error: Invalid action")
                return False, steps

# Example usage
if __name__ == "__main__":
    g = Grammar()
    first = g.compute_first()
    follow = g.compute_follow(first)
    print("First sets:", first)
    print("Follow sets:", follow)
    states, transitions, state_map = g.build_lr0_automaton(first)
    print("Number of states:", len(states))
    action, goto_table, productions_list = g.build_slr1_table(states, transitions, state_map, follow)
    print("Action table:", action)
    print("Goto table:", goto_table)
    # Test parse
    success, steps = g.parse("id + id * id", action, goto_table, productions_list)
    print("Parse success:", success)
    for step in steps:
        print(step)