# Inference / 推理优化

## Evidence questions

- **运行条件**  写出硬件型号、模型版本、输入长度和批大小，固定对照条件。
  **Test setup**  Keep device, model version, input length and batch size fixed across runs.
- **速度与质量**  同一测试集并排列出基线与改进版的延迟、吞吐量和精度。
  **Speed and quality**  Put baseline and new latency, throughput and accuracy on the same test set side by side.
- **改动贡献**  每次只改一项，记录加速收益和显存代价。保留原始日志位置。
  **Isolated effect**  Change one component at a time. Record speed, memory cost and the log location.

## cc19-bupt-deck

**推理大模型的训练调优与性能加速的协同优化**

Training and accelerating large reasoning models
2025 Challenge Cup · Science & technology First prize · Special track Beijing University of Posts and Telecommunications

先对读答辩第 5 页与技术汇编原文件第 11 页的架构图。再翻到答辩第 16–19 页，看加速后精度有没有变化。

Compare the architecture on slide 5 with page 11 of the team’s compilation. On slides 16–19, check whether faster inference changed accuracy.

- [Slides · PPTX](<https://raw.githubusercontent.com/dinosaur666/Challenge-Cup-2025/40394ccfcd520ec0fdb88515c233dcda307bb6c1/%E5%86%B3%E8%B5%9B%E7%AD%94%E8%BE%A9/BUPT-ParCIS-%E7%AD%94%E8%BE%A9PPT.pptx>)  (cc19-bupt-deck)
- [Compilation · pp. 7–42](<https://github.com/dinosaur666/Challenge-Cup-2025/blob/40394ccfcd520ec0fdb88515c233dcda307bb6c1/%E5%86%B3%E8%B5%9B%E7%AD%94%E8%BE%A9/%E6%8C%91%E6%88%98%E6%9D%AF-%E7%AD%94%E8%BE%A9%E6%9D%90%E6%96%99.pdf>)  (cc19-bupt-excerpt)
- [Award record](<https://bbs.huaweicloud.com/forum/thread-02126198836592877007-1-1.html>)
