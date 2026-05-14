#!/usr/bin/env python3
"""
Simple netlist comparator - compares two Verilog netlists at module instance level
Usage: python3 netlist_compare.py <netlist1.v> <netlist2.v> [top_module]
"""
import sys
import re
from collections import defaultdict

def parse_netlist(filename):
    """Parse Verilog netlist and extract module instances and connections"""
    with open(filename, 'r') as f:
        content = f.read()
    
    # Remove comments
    content = re.sub(r'//.*?\n', '\n', content)
    content = re.sub(r'/\*.*?\*/', '', content, flags=re.DOTALL)
    
    modules = {}
    
    # Find all module definitions
    module_pattern = r'module\s+(\w+)\s*[#(].*?endmodule'
    for m in re.finditer(module_pattern, content, re.DOTALL):
        module_body = m.group(0)
        module_name = m.group(1)
        
        # Find instances: module_type instance_name ( ... )
        instances = {}
        inst_pattern = r'(\w+)\s+(\w+)\s*\(([^;]*?)\)\s*;'
        for inst_m in re.finditer(inst_pattern, module_body, re.DOTALL):
            cell_type = inst_m.group(1)
            inst_name = inst_m.group(2)
            port_str = inst_m.group(3)
            
            # Skip keywords
            if cell_type in ['module', 'input', 'output', 'wire', 'reg', 'assign', 'if', 'else', 'begin', 'end']:
                continue
            
            # Parse port connections
            ports = {}
            port_pattern = r'\.(\w+)\s*\(([^)]*)\)'
            for port_m in re.finditer(port_pattern, port_str):
                port_name = port_m.group(1)
                net_name = port_m.group(2).strip()
                ports[port_name] = net_name
            
            if ports:  # Only add if has named port connections
                instances[inst_name] = {'type': cell_type, 'ports': ports}
        
        # Find port declarations
        ports_decl = []
        for p in re.finditer(r'(input|output|inout)\s+(?:\[[\d:`\w-]+\])?\s*(\w+)', module_body):
            ports_decl.append({'dir': p.group(1), 'name': p.group(2)})
        
        # Find assigns
        assigns = {}
        for a in re.finditer(r'assign\s+(\S+)\s*=\s*([^;]+);', module_body):
            assigns[a.group(1).strip()] = a.group(2).strip()
        
        modules[module_name] = {
            'instances': instances,
            'ports': ports_decl,
            'assigns': assigns
        }
    
    return modules

def compare_netlists(file1, file2, top_module=None):
    print(f"\n{'='*60}")
    print(f"Netlist LVS Comparison")
    print(f"Circuit 1: {file1}")
    print(f"Circuit 2: {file2}")
    print(f"{'='*60}\n")
    
    modules1 = parse_netlist(file1)
    modules2 = parse_netlist(file2)
    
    print(f"Modules in Circuit 1: {list(modules1.keys())[:5]}")
    print(f"Modules in Circuit 2: {list(modules2.keys())[:5]}")
    
    # Find common top module
    if top_module is None:
        common = set(modules1.keys()) & set(modules2.keys())
        # Prefer user_project_wrapper
        if 'user_project_wrapper' in common:
            top_module = 'user_project_wrapper'
        elif common:
            top_module = list(common)[0]
        else:
            print("ERROR: No common modules found!")
            return
    
    print(f"\nComparing top module: {top_module}")
    print(f"{'='*60}")
    
    if top_module not in modules1:
        print(f"ERROR: {top_module} not found in Circuit 1")
        return
    if top_module not in modules2:
        print(f"ERROR: {top_module} not found in Circuit 2")
        return
    
    m1 = modules1[top_module]
    m2 = modules2[top_module]
    
    # Compare instances
    insts1 = set(m1['instances'].keys())
    insts2 = set(m2['instances'].keys())
    
    print(f"\n--- Instance Count ---")
    print(f"Circuit 1: {len(insts1)} instances")
    print(f"Circuit 2: {len(insts2)} instances")
    
    only_in_1 = insts1 - insts2
    only_in_2 = insts2 - insts1
    common_insts = insts1 & insts2
    
    if only_in_1:
        print(f"\nInstances only in Circuit 1:")
        for inst in sorted(only_in_1)[:10]:
            print(f"  {inst} ({m1['instances'][inst]['type']})")
    
    if only_in_2:
        print(f"\nInstances only in Circuit 2:")
        for inst in sorted(only_in_2)[:10]:
            print(f"  {inst} ({m2['instances'][inst]['type']})")
    
    # Compare power connections for common instances
    print(f"\n--- Power Connection Comparison (common instances) ---")
    power_pins = ['VPWR', 'VGND', 'VPB', 'VNB', 'vccd1', 'vssd1']
    mismatches = []
    
    for inst in sorted(common_insts):
        p1 = m1['instances'][inst]['ports']
        p2 = m2['instances'][inst]['ports']
        t1 = m1['instances'][inst]['type']
        t2 = m2['instances'][inst]['type']
        
        if t1 != t2:
            mismatches.append(f"  {inst}: type mismatch {t1} vs {t2}")
            continue
        
        for pin in power_pins:
            v1 = p1.get(pin)
            v2 = p2.get(pin)
            if v1 != v2 and (v1 is not None or v2 is not None):
                mismatches.append(f"  {inst}.{pin}: '{v1}' vs '{v2}'")
    
    if mismatches:
        print(f"Power connection mismatches ({len(mismatches)}):")
        for m in mismatches[:20]:
            print(m)
    else:
        print("No power connection mismatches found!")
    
    # Compare assigns
    print(f"\n--- Assign Statements ---")
    a1 = m1['assigns']
    a2 = m2['assigns']
    print(f"Circuit 1: {len(a1)} assigns")
    print(f"Circuit 2: {len(a2)} assigns")
    
    # Check key signal connections
    print(f"\n--- Key Signal Connections ---")
    key_signals = ['io_oeb', 'io_out', 'vccd1', 'vssd1']
    for sig in key_signals:
        # Check assigns containing this signal
        a1_matches = {k: v for k, v in a1.items() if sig in k or sig in v}
        a2_matches = {k: v for k, v in a2.items() if sig in k or sig in v}
        if a1_matches or a2_matches:
            print(f"\n{sig}:")
            for k, v in list(a1_matches.items())[:3]:
                print(f"  C1: assign {k} = {v[:50]}")
            for k, v in list(a2_matches.items())[:3]:
                print(f"  C2: assign {k} = {v[:50]}")
    
    print(f"\n{'='*60}")
    print("Comparison complete")

if __name__ == '__main__':
    if len(sys.argv) < 3:
        print(f"Usage: python3 {sys.argv[0]} <netlist1.v> <netlist2.v> [top_module]")
        print(f"\nExample:")
        print(f"  python3 {sys.argv[0]} verilog/gl/user_project_wrapper.v openlane/user_project_wrapper/runs/latest/06-yosys-synthesis/user_project_wrapper.nl.v")
        sys.exit(1)
    
    top = sys.argv[3] if len(sys.argv) > 3 else None
    compare_netlists(sys.argv[1], sys.argv[2], top)
