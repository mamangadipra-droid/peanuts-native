"""The games an APK carries by default: android/app/gradle.properties' nxGames is every game supported on Android (PEANUTS: peanuts/release-titles.txt, Switch 1 only)
(upstream: the profiles whose readiness.tsv has a status row), so a build made without -PnxGames never lacks one (a player's card once said "Could not prepare" for a game the APK did not have).
Each listed game has what build.gradle reads of it: game.tsv with build rows, and shader_map.tsv for Prepare's shaders."""
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
PROPS = REPO / 'android/app/gradle.properties'


def default_games():
    for line in PROPS.read_text(encoding='utf-8').splitlines():
        if line.startswith('nxGames='): return [g.strip() for g in line[len('nxGames='):].split(',') if g.strip()]
    return []


def release_titles():   # PEANUTS: Switch 1 games only (owner, 2026-11-26): nxGames is the release list, not upstream's readiness rows
    return set((REPO / 'peanuts/release-titles.txt').read_text(encoding='utf-8').split())


class Games(unittest.TestCase):
    def test_every_supported_game_by_default(self):
        games = default_games()
        self.assertTrue(games, 'gradle.properties has no nxGames row')
        self.assertEqual(len(games), len(set(games)), 'a game twice in nxGames')
        self.assertEqual(set(games), release_titles(), 'nxGames must be peanuts/release-titles.txt')   # PEANUTS begin: Switch 1 only
        self.assertEqual(games[0], '01007EF00011E000', 'the first (the default game, the self-test\'s host) stays Breath of the Wild')
        self.assertFalse([g for g in games if not g.startswith('01')], 'a Switch 2 title ID in nxGames (Peanuts Native is Switch 1 only)')   # PEANUTS end

    def test_listed_games_have_what_the_build_reads(self):
        for g in default_games():
            d = REPO / 'dm/games' / g
            self.assertTrue((d / 'game.tsv').is_file(), f'{g}: no game.tsv')
            self.assertTrue(any(l.startswith('build\t') for l in (d / 'game.tsv').read_text(encoding='utf-8').splitlines()), f'{g}: no build row (Prepare checks dumps against them)')
            self.assertTrue((d / 'shader_map.tsv').is_file(), f'{g}: no shader_map.tsv (Prepare builds its shaders from it)')

    def test_no_single_game_default(self):   # the old one-game default (nxGame) is gone: build.gradle reads nxGames
        self.assertNotIn('\nnxGame=', '\n' + PROPS.read_text(encoding='utf-8'))


    def test_l_a_noire_experimental_profile_is_not_in_release_default(self):
        title = '0100830004FB6000'
        self.assertNotIn(title, default_games())
        self.assertNotIn(title, release_titles())
        profile = REPO / 'dm/games' / title
        rows = (profile / 'game.tsv').read_text(encoding='utf-8').splitlines()
        self.assertTrue(any(row.startswith('title_id\t' + title) for row in rows))
        build_rows = [row.split('\\t') for row in rows if row.startswith('build\\t')]
        self.assertEqual(len(build_rows), 1, 'the experimental profile must register exactly its base build')
        build = build_rows[0]
        self.assertEqual(build[1:3], ['v0', '0'], 'build row must keep version and display version in separate TSV fields')
        modules = dict(field.split('=', 1) for field in build[3:] if '=' in field)
        self.assertEqual(set(modules), {'main', 'rtld', 'sdk', 'subsdk0', 'subsdk1', 'subsdk2'})
        self.assertEqual(modules['main'], 'ea92897a5be7ae42838b00eeb7a63415')
        self.assertTrue(all(len(value) == 32 for value in modules.values()), 'every NSO Build ID must be a full 16-byte ID')
        # An experimental shader_map.tsv is allowed for manual APK trials; release lists remain unchanged.
        self.assertTrue((profile / 'shader_map.tsv').is_file())
        self.assertIn('NOT RELEASE-READY', rows[0])

if __name__ == '__main__':
    unittest.main()
