from StaticError import *
from Symbol import *
from functools import *

def is_valid_number(value):
    return value.isdigit() 

def is_valid_string(value):
    return value[0] == "'" and value[-1] == "'" and all(c.isalnum() for c in value[1:-1])

def is_valid_identifier_name(name):
    return name[0].islower() and all(c.isalnum() or c == '_' for c in name)

def get_symbol_info(name, table, command_line, scope_level):
    if scope_level < 0:
        raise Undeclared(command_line)
    
    current_scope = table[scope_level]
    
    if name in current_scope:
        return current_scope[name], scope_level
    else:
        return get_symbol_info(name, table, command_line, scope_level - 1)    

def insert_handler(table, args):
    if len(args) != 3 or not is_valid_identifier_name(args[1]) or args[2] not in ["number", "string"]:
        raise InvalidInstruction(" ".join(args))
    
    name, type_ = args[1], args[2]
    if name in table[-1]:
        raise Redeclared(" ".join(args))
    
    current_scope = dict(table[-1])
    current_scope[name] = type_
    
    return table[:-1] + [current_scope], "success"

def assign_handler(table, args):
    if len(args) != 3 or not is_valid_identifier_name(args[1]):
        raise InvalidInstruction(" ".join(args))
    
    name, value = args[1], args[2]
    
    def get_type(value):
        if is_valid_number(value):
            return "number"
        elif is_valid_string(value):
            return "string"
        elif is_valid_identifier_name(value):
            result_type, _ = get_symbol_info(value, table, " ".join(args), len(table) - 1)
            return result_type
        else:
            raise InvalidInstruction(" ".join(args))        

    value_type = get_type(value)
    type_, _ = get_symbol_info(name, table, " ".join(args), len(table) - 1)
    
    if type_ != value_type:
        raise TypeMismatch(" ".join(args))
    
    return table, "success"

def begin_handler(table, args):
    if len(args) != 1:
        raise InvalidInstruction(" ".join(args))
    
    return table + [{}], None

def end_handler(table, args):
    if len(args) != 1:
        raise InvalidInstruction(" ".join(args))
    
    if len(table) == 1:
        raise UnknownBlock()
    
    return table[:-1], None

def lookup_handler(table, args):
    if len(args) != 2 or not is_valid_identifier_name(args[1]):
        raise InvalidInstruction(" ".join(args))
    
    name = args[1]
    _, scope_level = get_symbol_info(name, table, " ".join(args), len(table) - 1)
    
    return table, str(scope_level)

def print_handler(table, args, reverse = False):
    if len(args) != 1:
        raise InvalidInstruction(" ".join(args))
    
    def get_identifiers_info(scope_level = len(table) - 1, seen_list = set()):
        if scope_level < 0:
            return []
            
        current_scope = table[scope_level]
        result = [(name, scope_level) for name in current_scope if name not in seen_list]
        new_seen_list = seen_list.union(current_scope.keys())
            
        return get_identifiers_info(scope_level - 1, new_seen_list) + result
    
    identifiers_info_list = get_identifiers_info()
    output = list(map(lambda x: f"{x[0]}//{x[1]}", identifiers_info_list))
    
    return table, " ".join(output if not reverse else output[::-1])

def rprint_handler(table, args):
    return print_handler(table, args, reverse = True)

def simulate(list_of_commands):
    """
    Executes a list of commands and processes them sequentially.

    Args:
        list_of_commands (list[str]): A list of commands to be executed.

    Returns:
        list[str]: A list of return messages corresponding to each command.
    """
      
    handlers = {
        "INSERT": insert_handler,
        "ASSIGN": assign_handler,
        "BEGIN": begin_handler,
        "END": end_handler,
        "LOOKUP": lookup_handler,
        "PRINT": print_handler,
        "RPRINT": rprint_handler,
    }
    
    def process_command(current_state, command_line):
        table, outputs = current_state
        args = command_line.split(" ")
        
        def raise_invalid_instruction(_, __):
            raise InvalidInstruction(command_line)
        
        command_handler = handlers.get(args[0], raise_invalid_instruction)
        new_table, result = command_handler(table, args)
        new_outputs = outputs + [result] if result is not None else outputs
        
        return new_table, new_outputs
        
    try:
        table, outputs = reduce(process_command, list_of_commands, ([{}], []))    
        if len(table) > 1:
            raise UnclosedBlock(len(table) - 1)
        
        return outputs
    
    except StaticError as e:
        return [str(e)]
