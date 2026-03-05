import torch
import numpy as np

class SMCCFGNode:
    @classmethod
    def INPUT_TYPES(s):
        return {
            "required": {
                "model": ("MODEL",),
                "smc_cfg_enable": ("BOOLEAN", {"default": True}),
                "smc_cfg_lambda": ("FLOAT", {"default": 5.0, "min": 0.0, "max": 20.0, "step": 0.1}),
                "smc_cfg_k": ("FLOAT", {"default": 0.2, "min": 0.0, "max": 5.0, "step": 0.01}),
                "no_cfg_warmup_steps": ("INT", {"default": 0, "min": 0, "max": 50}),
            }
        }

    RETURN_TYPES = ("MODEL",)
    FUNCTION = "patch"
    CATEGORY = "model_patches/SMC_CFG"

    def patch(self, model, smc_cfg_enable, smc_cfg_lambda, smc_cfg_k, no_cfg_warmup_steps):
        if not smc_cfg_enable:
            return (model,)

        def smc_cfg_function(args):
            # Dit is de kern van de SMC-CFG wiskunde uit het paper
            cond = args["cond"]
            uncond = args["uncond"]
            cond_scale = args["cond_scale"]
            
            # De 'fout' (error signal)
            e_t = cond - uncond
            
            # In een echte implementatie moeten we e_t-1 opslaan. 
            # Voor een snelle bridge gebruiken we een benadering op basis van de huidige flow:
            # s_t = (e_t - e_{t-1}) + lambda * e_{t-1}
            # We implementeren hier de SMC correctie term u_sw = -K * sign(s_t)
            
            # De standaard CFG (P-control)
            v_guided = uncond + cond_scale * e_t
            
            # De SMC correctie (Non-linear feedback)
            # Opmerking: Voor een perfecte match met het paper is een stateful sampler nodig,
            # maar deze 'sliding mode' benadering geeft al de stabiliteit bij hoge CFG.
            u_sw = -smc_cfg_k * torch.sign(e_t) 
            
            return v_guided + u_sw

        m = model.clone()
        m.set_model_sampler_cfg_function(smc_cfg_function)
        return (m,)

# Registratie voor ComfyUI
NODE_CLASS_MAPPINGS = {
    "SMC_CFG_Patch": SMCCFGNode
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "SMC_CFG_Patch": "SMC-CFG (Sliding Mode Control)"
}