type Props = { label: string; leaving: boolean; onEnter: () => void };

export default function Entry({ label, leaving, onEnter }: Props) {
  return (
    <section className={"entry" + (leaving ? " leaving" : "")} data-testid="entry" aria-label="进入界面">
      <div className="entry-media">
        <img src="/media/entry-keys.jpg" alt="手握新房钥匙的实景照片（装饰示意图）" />
        <div className="entry-media-shade" />
        <div className="entry-brand">
          <span className="mark">守</span>
          <div>
            <b>租安 LeaseGuard</b>
            <small>租赁押金 · 风险审查与证据整理</small>
          </div>
        </div>
        <div className="entry-pill">{label}</div>
        <div className="entry-quote-card">
          <span className="k">退租时最有用的三样东西</span>
          <strong>合同原文 · 押金条款 · 入住对照</strong>
        </div>
        <div className="entry-media-caption">图 / Pexels · Jakub Żerdzicki（装饰示意图，非案件证据）</div>
      </div>

      <div className="entry-panel">
        <div className="entry-copy">
          <span className="entry-kicker">租赁押金 · 风险审查与证据整理</span>
          <h1>把押金的事，<br />说清楚。</h1>
          <p className="entry-lede">
            从合同原文到返还区间，再到一份可导出的调解材料——一步一步来，每一步都看得见依据。
          </p>
          <div className="entry-steps">
            <div className="es"><span className="n">01</span><div><b>合同审查</b><small>定位押金与自然损耗条款原句</small></div></div>
            <div className="es"><span className="n">02</span><div><b>押金核算</b><small>逐项核对扣款与参考返还区间</small></div></div>
            <div className="es"><span className="n">03</span><div><b>争议材料</b><small>核对事实与证据后导出，不代为提交</small></div></div>
          </div>
          <div className="entry-cta">
            <button type="button" className="entry-btn" onClick={onEnter}>
              进入案件工作台 <span aria-hidden="true">→</span>
            </button>
            <span className="entry-hint">约 1 秒过渡 · 可随时返回</span>
          </div>
          <div className="entry-tip">
            <img src="/media/entry-living.jpg" alt="客厅与木地板实景（装饰示意图）" />
            <div>
              <b>入住时多拍一张，退租时少争一句。</b>
              <small>图 / Pexels · Lydia Griva（装饰示意图，非案件证据）</small>
            </div>
          </div>
        </div>
        <div className="entry-foot">
          <span>租安 LeaseGuard · 第三阶段原型</span>
          <span>合成数据仅供演示，不构成法律意见</span>
        </div>
      </div>
    </section>
  );
}
