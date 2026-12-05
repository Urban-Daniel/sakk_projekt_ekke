import { describe, expect, it } from 'vitest';
import { evalHu, fmt, isError, localizeText, outcomeLabel, PROMO_CHOICES, sanHu, timeControlLabel, toUci } from './lib';

describe('fmt', () => {
  it('formats minutes and seconds', () => {
    expect(fmt(300_000)).toBe('5:00');
    expect(fmt(61_000)).toBe('1:01');
    expect(fmt(9_100)).toBe('0:10'); // felfelé kerekít, hogy ne mutasson korábban 0:00-t
  });
  it('never goes negative', () => {
    expect(fmt(-500)).toBe('0:00');
  });
});

describe('toUci', () => {
  it('builds plain and promotion moves', () => {
    expect(toUci('e2', 'e4')).toBe('e2e4');
    expect(toUci('e7', 'e8', 'n')).toBe('e7e8n');
  });
});

describe('promotion choices', () => {
  it('offers exactly the four legal pieces', () => {
    expect(PROMO_CHOICES.map((c) => c.key).join('')).toBe('qrbn');
  });
});

describe('labels', () => {
  it('time control', () => {
    expect(timeControlLabel(300, 3)).toBe('5+3');
    expect(timeControlLabel(0, 0)).toBe('óra nélkül');
  });
  it('outcome from the player perspective', () => {
    expect(outcomeLabel('1-0', 'white')).toBe('Nyertél');
    expect(outcomeLabel('1-0', 'black')).toBe('Vesztettél');
    expect(outcomeLabel('0-1', 'black')).toBe('Nyertél');
    expect(outcomeLabel('1/2-1/2', 'white')).toBe('Döntetlen');
    expect(outcomeLabel(null, 'white')).toBe('');
  });
});

describe('magyar bábunevek', () => {
  it('figuralépések teljes névvel', () => {
    expect(sanHu('Qxf5+')).toBe('Királynő xf5+');
    expect(sanHu('Nf3')).toBe('Huszár f3');
    expect(sanHu('Bc4')).toBe('Futó c4');
    expect(sanHu('Re1')).toBe('Bástya e1');
    expect(sanHu('Kg1')).toBe('Király g1');
    expect(sanHu('Nbd2')).toBe('Huszár bd2');
  });
  it('gyalog, sánc, átváltozás', () => {
    expect(sanHu('e4')).toBe('e4');
    expect(sanHu('exd5')).toBe('exd5');
    expect(sanHu('O-O')).toBe('Rövid sánc');
    expect(sanHu('O-O-O+')).toBe('Hosszú sánc+');
    expect(sanHu('e8=Q#')).toBe('e8=Királynő#');
    expect(sanHu(null)).toBe('');
  });
  it('szövegben csak a lépéseket cseréli, és idempotens', () => {
    const t = localizeText('A Qxf5 helyett a Nf3 volt jobb, de az e4 mező is jó.');
    expect(t).toBe('A Királynő xf5 helyett a Huszár f3 volt jobb, de az e4 mező is jó.');
    expect(localizeText(t)).toBe(t);
  });
  it('átváltozás felajánlott bábui', () => {
    expect(PROMO_CHOICES.map((c) => c.label)).toEqual(['Királynő', 'Bástya', 'Futó', 'Huszár']);
  });
});

describe('elemzés feliratok', () => {
  it('matt értékelés magyarul', () => {
    expect(evalHu('+0.35')).toBe('+0.35');
    expect(evalHu('M3')).toBe('matt 3 lépésben');
    expect(evalHu('-M2')).toBe('matt ellened 2 lépésben');
  });
  it('hibaosztályok', () => {
    expect(['ok', 'book', 'inaccuracy', 'mistake', 'blunder'].filter(isError)).toEqual(['inaccuracy', 'mistake', 'blunder']);
  });
});
