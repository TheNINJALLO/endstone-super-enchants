from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from endstone import Player
from endstone.command import Command, CommandSender
from endstone.nbt import CompoundTag, ListTag, ShortTag, StringTag

from endstone_super_enchants.super_enchants import MAX_LEVEL, SuperEnchantsPlugin


@pytest.fixture(autouse=True)
def runtime_entries(monkeypatch):
    # A deliberately different registry ID detects accidental legacy ID tables.
    import endstone_super_enchants.super_enchants as module
    def entry(ench_id, level):
        if ench_id != 'minecraft:sharpness':
            return None
        return CompoundTag({'id': ShortTag(509), 'lvl': ShortTag(level)})
    monkeypatch.setattr(module, '_runtime_enchant_entry', entry)


class Harness:
    _apply_enchants_to_item = SuperEnchantsPlugin._apply_enchants_to_item
    _apply_enchants_via_nbt = SuperEnchantsPlugin._apply_enchants_via_nbt
    _strip_enchants_from_item = SuperEnchantsPlugin._strip_enchants_from_item
    _give_enchanted_book = SuperEnchantsPlugin._give_enchanted_book
    _find_target_player = SuperEnchantsPlugin._find_target_player
    _get_hand_item = SuperEnchantsPlugin._get_hand_item
    _set_hand_item = SuperEnchantsPlugin._set_hand_item
    _armor_pieces = SuperEnchantsPlugin._armor_pieces
    _set_armor_piece = SuperEnchantsPlugin._set_armor_piece


def nbt_item():
    # Real native tags catch unsupported Python-dict methods in the fallback.
    return SimpleNamespace(type='minecraft:diamond_sword', amount=1, nbt=CompoundTag())


def test_fallback_preserves_unknown_entries_and_updates_the_correct_index():
    item = nbt_item()
    item.nbt['display'] = CompoundTag({'Name': StringTag('Keep me')})
    item.nbt['ench'] = ListTag([
        CompoundTag({'id': ShortTag(999), 'lvl': ShortTag(1)}),
        CompoundTag({'id': ShortTag(34), 'lvl': ShortTag(1)}),
    ])
    plugin = Harness()
    assert plugin._apply_enchants_via_nbt(item, ['minecraft:sharpness', 'minecraft:sharpness'], MAX_LEVEL) == 2
    assert len(item.nbt['ench']) == 3
    assert item.nbt['ench'][0]['id'].value == 999
    assert item.nbt['ench'][1]['id'].value == 34
    assert item.nbt['ench'][2]['id'].value == 509
    assert item.nbt['ench'][2]['lvl'].value == MAX_LEVEL
    assert item.nbt['display']['Name'].value == 'Keep me'


@pytest.mark.parametrize(('requested', 'expected'), [(99999, MAX_LEVEL), (0, 1), (-7, 1)])
def test_failed_meta_uses_real_nbt_and_clamps_the_level(requested, expected):
    item = nbt_item()
    assert Harness()._apply_enchants_to_item(item, 'sharpness', requested) == 1
    assert item.nbt['ench'][0]['lvl'].value == expected


def test_rejected_metadata_write_does_not_report_a_phantom_success():
    item = nbt_item()
    item.item_meta = SimpleNamespace(add_enchant=Mock(return_value=True))
    item.set_item_meta = Mock(return_value=False)
    assert Harness()._apply_enchants_to_item(item, 'sharpness', MAX_LEVEL) == 1
    assert item.nbt['ench'][0]['id'].value == 509


def test_strip_uses_native_compound_membership_and_keeps_other_tags():
    item = nbt_item()
    item.nbt['ench'] = ListTag([CompoundTag({'id': ShortTag(11), 'lvl': ShortTag(99)})])
    item.nbt['custom'] = StringTag('unchanged')
    assert Harness()._strip_enchants_from_item(item) == 1
    assert len(item.nbt['ench']) == 0
    assert item.nbt['custom'].value == 'unchanged'


class Book:
    def __init__(self, type, amount):
        self.type, self.amount = type, amount
        self.max_stack_size = 1


@pytest.mark.parametrize(('spaces', 'count', 'accepted'), [(0, 1, False), (1, 2, False), (2, 2, True)])
def test_books_check_full_capacity_before_inserting(monkeypatch, spaces, count, accepted):
    import endstone.inventory
    monkeypatch.setattr(endstone.inventory, 'ItemStack', Book)
    inventory = SimpleNamespace(size=spaces, max_stack_size=64,
                                get_item=lambda slot: None, add_item=Mock(return_value={}))
    player = SimpleNamespace(inventory=inventory, send_message=Mock())
    plugin = Harness()
    plugin._apply_enchants_to_item = Mock(return_value=1)
    assert plugin._give_enchanted_book(player, 'sharpness', 10, count) == int(accepted)
    assert inventory.add_item.called is accepted


def test_invalid_enchant_command_reports_failure_instead_of_applied_zero():
    player = Mock(spec=Player)
    player.scoreboard_tags = ['opsec']
    player.inventory = SimpleNamespace(item_in_main_hand=nbt_item())
    assert SuperEnchantsPlugin.on_command(Harness(), player, Command('op_enchant'), ['not_an_enchant', '99'])
    assert 'Could not apply' in player.send_message.call_args.args[0]


COMMAND_CASES = [
    ('op_enchant', ['sharpness', '99']),
    ('op_enchant_armor', ['sharpness', '99']),
    ('strip_enchants', []),
    ('strip_enchants_armor', []),
    ('op_book', ['sharpness', '99']),
]


@pytest.mark.parametrize(('name', 'args'), COMMAND_CASES)
def test_every_command_reaches_its_handler_for_a_tagged_player(name, args):
    plugin = Harness()
    plugin._give_enchanted_book = Mock(return_value=1)
    player = Mock(spec=Player)
    player.scoreboard_tags = ['opsec']
    player.inventory = SimpleNamespace(item_in_main_hand=nbt_item(), helmet=nbt_item(),
                                       chestplate=nbt_item(), leggings=nbt_item(), boots=nbt_item())
    assert SuperEnchantsPlugin.on_command(plugin, player, Command(name), args)
    messages = [call.args[0] for call in player.send_message.call_args_list]
    assert messages and all('Syntax' not in message and 'Unauthorized' not in message for message in messages)
    if name == 'op_book':
        plugin._give_enchanted_book.assert_called_once_with(player, 'sharpness', 99, 1)
    elif name == 'op_enchant':
        assert player.inventory.item_in_main_hand.nbt['ench'][0]['lvl'].value == 99
    elif name == 'op_enchant_armor':
        assert all(getattr(player.inventory, slot).nbt['ench'][0]['lvl'].value == 99
                   for slot in ('helmet', 'chestplate', 'leggings', 'boots'))


@pytest.mark.parametrize(('name', 'args'), COMMAND_CASES)
def test_every_command_without_the_tag_returns_an_access_message(name, args):
    player = Mock(spec=Player)
    player.scoreboard_tags = []
    player.score_tag = ''
    assert SuperEnchantsPlugin.on_command(Harness(), player, Command(name), args)
    assert 'Unauthorized' in player.send_message.call_args.args[0]


@pytest.mark.parametrize(('name', 'args'), COMMAND_CASES)
def test_every_command_rejects_console_with_a_player_only_message(name, args):
    console = Mock(spec=CommandSender)
    assert SuperEnchantsPlugin.on_command(Harness(), console, Command(name), args)
    assert 'only be used by players' in console.send_message.call_args.args[0]
