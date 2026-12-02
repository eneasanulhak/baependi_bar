import { describe, expect, it } from 'vitest';

import { formatarDataHora, formatarDia, formatarHora } from '../src/domain/datas';
import {
  comparar,
  deCentavos,
  ehZero,
  formatarReais,
  lerEntrada,
  paraCentavos,
  somar,
  subtrair,
} from '../src/domain/dinheiro';
import { formatarTelefone } from '../src/domain/telefone';

describe('dinheiro', () => {
  it('converte entre string da API e centavos', () => {
    expect(paraCentavos('12.50')).toBe(1250);
    expect(paraCentavos('12.5')).toBe(1250);
    expect(paraCentavos('7')).toBe(700);
    expect(paraCentavos('-5.00')).toBe(-500);
    expect(deCentavos(1250)).toBe('12.50');
    expect(deCentavos(5)).toBe('0.05');
    expect(deCentavos(-500)).toBe('-5.00');
  });

  it('recusa formatos inválidos', () => {
    expect(() => paraCentavos('1.234')).toThrow();
    expect(() => paraCentavos('abc')).toThrow();
    expect(() => deCentavos(1.5)).toThrow();
  });

  it('soma sem erro de float', () => {
    // 0.1 + 0.2 em float daria 0.30000000000000004
    expect(somar('0.10', '0.20')).toBe('0.30');
    expect(somar('30.00', '20.00')).toBe('50.00');
    expect(somar()).toBe('0.00');
    expect(subtrair('50.00', '45.00')).toBe('5.00');
    expect(subtrair('45.00', '50.00')).toBe('-5.00');
  });

  it('compara', () => {
    expect(comparar('10.00', '10')).toBe(0);
    expect(comparar('9.99', '10.00')).toBe(-1);
    expect(comparar('10.01', '10.00')).toBe(1);
    expect(ehZero('0.00')).toBe(true);
  });

  it('formata em reais', () => {
    expect(formatarReais('12.50')).toBe('R$ 12,50');
    expect(formatarReais('1234.5')).toBe('R$ 1.234,50');
    expect(formatarReais('1234567.00')).toBe('R$ 1.234.567,00');
    expect(formatarReais('0')).toBe('R$ 0,00');
    expect(formatarReais('-5.00')).toBe('-R$ 5,00');
  });

  it('lê o que a pessoa digita', () => {
    expect(lerEntrada('12')).toBe('12.00');
    expect(lerEntrada('12,5')).toBe('12.50');
    expect(lerEntrada('12.50')).toBe('12.50');
    expect(lerEntrada('1.234,50')).toBe('1234.50');
    expect(lerEntrada('1.234')).toBe('1234.00');
    expect(lerEntrada('R$ 8,00')).toBe('8.00');
    expect(lerEntrada('')).toBeNull();
    expect(lerEntrada('12,345')).toBeNull();
    expect(lerEntrada('-3')).toBeNull();
    expect(lerEntrada('abc')).toBeNull();
  });
});

describe('datas', () => {
  it('mostra no horário de Brasília', () => {
    expect(formatarDataHora('2026-12-02T01:10:00Z')).toBe('01/12 22:10');
    expect(formatarHora('2026-12-02T04:00:00Z')).toBe('01:00');
  });

  it('formata dia operacional sem mexer no fuso', () => {
    expect(formatarDia('2026-12-01')).toBe('01/12/2026');
  });
});


describe('formatarTelefone', () => {
  it('formata celular e fixo', () => {
    expect(formatarTelefone('35999990000')).toBe('(35) 99999-0000');
    expect(formatarTelefone('3532221111')).toBe('(35) 3222-1111');
  });

  it('vazio e formatos inesperados', () => {
    expect(formatarTelefone(null)).toBe('');
    expect(formatarTelefone('123')).toBe('123');
  });
});
