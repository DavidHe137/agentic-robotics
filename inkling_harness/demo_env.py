import numpy as np

from pear.envs.libero.env import LiberoEnv
from pear.envs.libero.harness_env import HarnessLiberoEnv


class DemoLiberoEnv(HarnessLiberoEnv):
    def __init__(self, suite, task_id, trial_id, init=None):
        super().__init__(suite, task_id, trial_id)
        self.init = init

    def _open_scene(self):
        if self.init is None:
            return super()._open_scene()
        self._close_scene()
        self.scene = self._scene_cls(bddl_file_name=self._benchmark().get_task_bddl_file_path(self.task_id),
                                     camera_heights=self.FRAME_SIZE, camera_widths=self.FRAME_SIZE, hard_reset=False)
        self.scene.seed(self.SEED)
        self.scene.reset()
        self.scene.set_init_state(np.load(self.init))
        for _ in range(self.STABILIZATION_STEP_N - 1):
            self._step(self.STABILIZATION_ACTION)
        observation, _, _, _ = self.scene.step(self.STABILIZATION_ACTION)
        return observation

    @classmethod
    def task_name(cls, env_args):
        return LiberoEnv.task_name({k: v for k, v in env_args.items() if k != "init"})
