import { describe, expect, it } from 'vitest';
import { legalDests, replay, squaresOf, turnOf, uciFromSan } from './chessutil';

const START = 'rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1';

describe('replay', () => {
  it('visszajátssza a lépéseket, SAN-nal és állásokkal', () => {
    const r = replay(['e2e4', 'e7e5', 'g1f3']);
    expect(r.sans).toEqual(['e4', 'e5', 'Nf3']);
    expect(r.fens).toHaveLength(4);
    expect(r.fens[0]).toBe(START);
  });
  it('jelzi a sakkot és a mattot', () => {
    const r = replay(['e2e4', 'e7e5', 'd1h5', 'b8c6', 'f1c4', 'g8f6', 'h5f7']);
    expect(r.sans[6]).toBe('Qxf7#');
    expect(r.checks[7]).toBe(true);
    expect(r.checks[6]).toBe(false);
  });
  it('szabálytalan lépésnél megáll', () => {
    expect(replay(['e2e4', 'e2e4']).sans).toEqual(['e4']);
  });
});

describe('segédek', () => {
  it('squaresOf', () => {
    expect(squaresOf('e2e4')).toEqual(['e2', 'e4']);
    expect(squaresOf('e7e8q')).toEqual(['e7', 'e8']);
    expect(squaresOf(undefined)).toBeUndefined();
  });
  it('uciFromSan', () => {
    expect(uciFromSan(START, 'e4')).toBe('e2e4');
    expect(uciFromSan(START, 'Nf3')).toBe('g1f3');
    expect(uciFromSan(START, 'Qh5')).toBeUndefined();
  });
  it('turnOf és legalDests', () => {
    expect(turnOf(START)).toBe('white');
    expect(turnOf('rnbqkbnr/pppppppp/8/8/4P3/8/PPPP1PPP/RNBQKBNR b KQkq e3 0 1')).toBe('black');
    expect(legalDests(START).get('e2')).toEqual(expect.arrayContaining(['e3', 'e4']));
    expect(legalDests(START).get('e1')).toBeUndefined();
  });
});
