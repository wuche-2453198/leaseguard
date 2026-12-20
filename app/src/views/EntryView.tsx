import { Button } from '../components/ui'

export function EntryView({ onEnter }: { onEnter: () => void }) {
  return (
    <div className="entry-page" data-testid="entry">
      <header className="entry-top">
        <div className="entry-brand">
          <span className="brand-mark" aria-hidden="true"><i /><i /><i /><i /></span>
          <span><strong>租安</strong><small>LeaseGuard · 住房租赁证据与押金核算</small></span>
        </div>
        <span className="entry-badge">本机原型 · PostgreSQL 会话</span>
      </header>

      <main className="entry-main">
        <section className="entry-copy">
          <span className="eyebrow">签约前到退租后的四条线路</span>
          <h1>把一份租赁合同，<br />读成可以回查的证据。</h1>
          <p>合同审查、入住存证、押金核算和争议材料共用同一个案件。每一次确认、版本和证据来源都留在服务端记录里。</p>
          <ul className="entry-points">
            <li><span>01</span><div><strong>原文与规则对照</strong><small>风险卡逐条回到合同原句、规则依据和页面定位。</small></div></li>
            <li><span>02</span><div><strong>确认与失效有迹可循</strong><small>输入变化时，旧确认和依赖它的材料会自动失效。</small></div></li>
            <li><span>03</span><div><strong>先核对，再导出</strong><small>材料由本人本机下载并自行提交，系统不代为提交。</small></div></li>
          </ul>
          <div className="entry-actions">
            <Button className="entry-enter" onClick={onEnter}>进入案件工作台</Button>
            <span className="entry-hint">进入后使用租客手机号或工作人员账号登录</span>
          </div>
          <p className="entry-foot">合成数据演示 · 本工具提供信息整理与风险提示，不构成法律意见。</p>
        </section>

        <section className="entry-media" aria-label="界面配图">
          <figure className="entry-photo entry-photo-main">
            <img src="/media/entry-keys.jpg" alt="交接钥匙的装饰示意图" />
            <figcaption>装饰示意图 · 非案件证据</figcaption>
          </figure>
          <div className="entry-photo-row">
            <figure className="entry-photo">
              <img src="/media/entry-living.jpg" alt="客厅自然光的装饰示意图" />
              <figcaption>装饰示意图 · 非案件证据</figcaption>
            </figure>
            <div className="entry-credit">
              <span className="eyebrow">图像来源</span>
              <p>Pexels License · 图 / Jakub Zerdzicki、Lydia Griva</p>
              <small>仅作进入页装饰，不参与审查、存证、核算或材料生成。</small>
            </div>
          </div>
        </section>
      </main>
    </div>
  )
}
