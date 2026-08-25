"""Mock test for buckshot.py — uses real discord.py for type stubbing but
never connects to Discord. Only tests the pure-Python logic."""

import random
import buckshot as bs


def test_resolve_shell():
    """The four cases that matter for real Buckshot."""
    assert bs.resolve_shell(bs.SHELL_LIVE,  'self')  == ('self',  True),  "live-self must swap"
    assert bs.resolve_shell(bs.SHELL_LIVE,  'enemy') == ('enemy', True),  "live-enemy must swap"
    assert bs.resolve_shell(bs.SHELL_BLANK, 'self')  == (None,    False), "blank-self must NOT swap (extra turn)"
    assert bs.resolve_shell(bs.SHELL_BLANK, 'enemy') == (None,    True),  "blank-enemy must swap"
    print("[OK] resolve_shell: 4 cases match real Buckshot rules")


def test_hp_scaling():
    assert bs.max_hp_for_round(1) == 2
    assert bs.max_hp_for_round(2) == 4
    assert bs.max_hp_for_round(3) == 5
    print("[OK] max_hp_for_round: 2 / 4 / 5")


def test_items_per_round():
    assert bs.items_per_round(1) == 0
    assert bs.items_per_round(2) == 2
    assert bs.items_per_round(3) == 4
    print("[OK] items_per_round: 0 / 2 / 4")


def test_refill_chambers():
    random.seed(42)
    for _ in range(50):
        chambers = bs.refill_chambers()
        assert 2 <= len(chambers) <= 8, f"bad length {len(chambers)}"
        assert bs.SHELL_LIVE  in chambers, "missing live shell"
        assert bs.SHELL_BLANK in chambers, "missing blank shell"
    print("[OK] refill_chambers: length 2-8, always has live + blank")


def test_extra_turn_only_for_blank_self():
    cases = [
        (bs.SHELL_LIVE,  'self'),
        (bs.SHELL_LIVE,  'enemy'),
        (bs.SHELL_BLANK, 'self'),
        (bs.SHELL_BLANK, 'enemy'),
    ]
    no_swap_count = 0
    for shell, target in cases:
        _, swap = bs.resolve_shell(shell, target)
        if not swap:
            no_swap_count += 1
            assert shell == bs.SHELL_BLANK and target == 'self', \
                f"wrong no-swap case: shell={shell} target={target}"
    assert no_swap_count == 1, "should be exactly 1 no-swap case (blank-self)"
    print("[OK] only blank-self is an extra turn")


def test_simulated_round_runs_to_zero_hp():
    random.seed(7)
    max_hp = bs.max_hp_for_round(1)
    p_hp, d_hp = max_hp, max_hp
    chambers = bs.refill_chambers()
    shooter = 'player'
    steps = 0
    while p_hp > 0 and d_hp > 0 and steps < 200:
        target = random.choice(['self', 'enemy'])
        shell = chambers.pop()
        if not chambers:
            chambers = bs.refill_chambers()
        damage_to, swap = bs.resolve_shell(shell, target)
        if damage_to == 'self':
            p_hp = max(0, p_hp - 1)
        elif damage_to == 'enemy':
            d_hp = max(0, d_hp - 1)
        if swap:
            shooter = 'dealer' if shooter == 'player' else 'player'
        steps += 1
    assert p_hp == 0 or d_hp == 0, "round should end with someone at 0 HP"
    print(f"[OK] simulated round ends in {steps} steps; HP p={p_hp} d={d_hp}")


def test_no_globals_used_for_state():
    """Regression: HP used to be written via globals() — that wrote to the
    module dict, not the closure, so cigar had no effect."""
    src = open('buckshot.py', encoding='utf-8').read()
    assert 'globals()' not in src, "globals() must not be used to mutate closure state"
    print("[OK] no globals() leaks in buckshot.py")


def test_timeout_penalty_actually_swaps():
    """Regression: line 475 used to be 'current_player = 'dealer' if True else 'player''
    which always set dealer (the constant is `True`). Make sure no such
    dead-code expressions survive."""
    src = open('buckshot.py', encoding='utf-8').read()
    assert "if True else" not in src, "dead-code ternary must be gone"
    print("[OK] no dead-code ternaries (timeout swap is unconditional)")


def test_all_powerups_present():
    assert {bs.P_MAG, bs.P_PHONE, bs.P_CIGAR, bs.P_BEER, bs.P_KNIFE, bs.P_CUFFS, bs.P_SAWED} == \
           set(bs.ALL_POWERUPS), "all 7 Buckshot powerups must be defined"
    print("[OK] all 7 powerups defined: magnifier, phone, cigar, beer, knife, handcuffs, sawed-off")


def main():
    test_resolve_shell()
    test_hp_scaling()
    test_items_per_round()
    test_refill_chambers()
    test_extra_turn_only_for_blank_self()
    test_simulated_round_runs_to_zero_hp()
    test_no_globals_used_for_state()
    test_timeout_penalty_actually_swaps()
    test_all_powerups_present()
    print("\nAll tests passed.")


if __name__ == '__main__':
    main()