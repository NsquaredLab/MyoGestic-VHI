# Concepts

How VHI works and why. The first time, read these in order.

- **[Architecture](architecture.md)** - the three tasks, the files, the hand model and how it is drawn.
- **[The two hands](hands.md)** - the control hand and the predicted hand: what each one is for and what drives it.
- **[LSL streams](lsl-streams.md)** - the streams VHI reads, one per degree of freedom, the two it publishes, and where
  it looks for them.
- **[gRPC control plane](grpc-control.md)** - why commands go over gRPC while poses stay on LSL.
- **[What drives the control hand](control-hand-drivers.md)** - pose streams or movements, and what each refuses while
  the other is live.
- **[Movements](movements.md)** - the built-in movements.
