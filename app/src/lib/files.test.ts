import { describe, expect, it } from 'vitest'
import { fullDate, money, shortDate } from './files'

describe('前端格式化辅助函数', () => {
  it('金额使用人民币符号和千位分隔', () => {
    expect(money(4200)).toContain('4,200')
    expect(money(0)).toContain('0')
  })

  it('空时间显示统一占位文案', () => {
    expect(shortDate()).toBe('尚未记录')
    expect(fullDate()).toBe('尚未记录')
  })

  it('有效时间可以格式化', () => {
    expect(fullDate('2026-12-20T04:10:00.000Z')).toMatch(/2026/)
  })
})
