(globalThis.TURBOPACK||(globalThis.TURBOPACK=[])).push(["object"==typeof document?document.currentScript:void 0,632327,e=>{"use strict";var t,i=e.i(271645),a=e.i(667865),r=e.i(951437),l=e.i(956789),n=e.i(552245),o=e.i(405934),s=e.i(96533),d=e.i(733332);let u=i.createContext(void 0);var p=e.i(31052);let c=((t={}).disabled="data-disabled",t.orientation="data-orientation",t.multiple="data-multiple",t);var m=e.i(843476);let g={multiple:e=>e?{[c.multiple]:""}:null},f=i.forwardRef(function(e,t){let{defaultValue:c,disabled:f=!1,loopFocus:h=!0,onValueChange:_,orientation:b="horizontal",multiple:v=!1,value:y,className:x,render:w,style:$,...k}=e,j=(0,s.f)(!0),P=function(e){let t=i.useContext(u);if(void 0===t&&!e)throw Error((0,d.f)(68));return t}(!0),S=i.useMemo(()=>void 0!==y||void 0!==c,[y,c]),z=(j?.disabled??!1)||(P?.disabled??!1)||f,[M,C]=(0,r.f)({controlled:y,default:void 0===y?c??l.v:void 0,name:"ToggleGroup",state:"value"}),N=(0,a.f)((e,t,i)=>{let a;v?(a=M.slice(),t?a.push(e):a.splice(M.indexOf(e),1)):a=t?[e]:[],_?.(a,i),i.isCanceled||C(a)}),I={disabled:z,multiple:v,orientation:b},O=i.useMemo(()=>({disabled:z,orientation:b,setGroupValue:N,value:M,isValueInitialized:S}),[z,b,N,M,S]),H={role:"group"},A=(0,n.f)("div",e,{enabled:!!j,state:I,ref:t,props:[H,k],stateAttributesMapping:g});return(0,m.jsx)(p.U.Provider,{value:O,children:j?A:(0,m.jsx)(o.f,{render:w,className:x,style:$,state:I,refs:[t],props:[H,k],stateAttributesMapping:g,loopFocus:h,enableHomeAndEndKeys:!0,orientation:b})})});e.s(["f",0,f],632327)},363785,31052,e=>{"use strict";var t=e.i(271645),i=e.i(951437),a=e.i(788015),r=e.i(552245),l=e.i(733332);let n=t.createContext(void 0);function o(e=!0){let i=t.useContext(n);if(void 0===i&&!e)throw Error((0,l.f)(7));return i}e.s(["U",0,n,"J",0,o],31052);var s=e.i(540886),d=e.i(348990),u=e.i(675606),p=e.i(380025),c=e.i(843476);let m=t.forwardRef(function(e,l){let{className:n,defaultPressed:m=!1,disabled:g=!1,form:f,onPressedChange:h,pressed:_,render:b,type:v,value:y,nativeButton:x=!0,style:w,...$}=e,k=(0,a.f)(y||void 0),j=o(),P=j?.value??[],S=j?void 0:m,z=(g||j?.disabled)??!1,[M,C]=(0,i.f)({controlled:j?void 0!==k&&P.indexOf(k)>-1:_,default:S,name:"Toggle",state:"pressed"}),{getButtonProps:N,buttonRef:I}=(0,s.f)({disabled:z,native:x}),O={disabled:z,pressed:M},H=[I,l],A=[{"aria-pressed":M,onClick(e){let t=!M,i=(0,u.j)(p.f.none,e.nativeEvent);h?.(t,i),i.isCanceled||(k&&j?.setGroupValue?.(k,t,i),i.isCanceled||C(t))}},$,N],L=(0,r.f)("button",e,{enabled:!j,state:O,ref:H,props:A}),E=t.useMemo(()=>({disabled:z,focusableWhenDisabled:!1}),[z]);return j?(0,c.jsx)(d.f,{tag:"button",render:b,className:n,style:w,metadata:E,state:O,refs:H,props:A}):L});e.s(["f",0,m],363785)},731565,e=>{"use strict";var t=e.i(115571),i=e.i(271645);function a(e){let i=t=>{"disableBlogPosts"===t.key&&e()},a=t=>{let{key:i}=t.detail;"disableBlogPosts"===i&&e()};return window.addEventListener("storage",i),window.addEventListener(t.M,a),()=>{window.removeEventListener("storage",i),window.removeEventListener(t.M,a)}}function r(){return"true"===(0,t.t)("disableBlogPosts")}e.s(["f",0,function(){return(0,i.useSyncExternalStore)(a,r,()=>!1)}])},636772,e=>{"use strict";var t=e.i(271645),i=e.i(115571);function a(e){let t=t=>{"disableShowPrompts"===t.key&&e()},a=t=>{let{key:i}=t.detail;"disableShowPrompts"===i&&e()};return window.addEventListener("storage",t),window.addEventListener(i.M,a),()=>{window.removeEventListener("storage",t),window.removeEventListener(i.M,a)}}function r(){return"true"===(0,i.t)("disableShowPrompts")}e.s(["f",0,function(){return(0,t.useSyncExternalStore)(a,r,()=>!1)}])},66330,e=>{"use strict";var t=e.i(735450);e.s(["f",0,(e,i,a,r)=>{if("extraction"===e)return`import requests

response = requests.post(
    ${JSON.stringify(`${i}/v1/extraction`)},  # Your LiteLLM Proxy URL
    headers={${JSON.stringify(r)}: "Bearer your_api_key"},
    json={
        "model": ${JSON.stringify(a)},
        "state": "Invoice #4471 from Acme Tools. Total $174.00, due in 30 days.",
        "fields": {
            "vendor": {"type": "text", "instructions": "Who sent the invoice?"},
            "total": {"type": "number", "unit": "USD"}
        }
    }
)

print(response.json()["answers"])`;return(0,t._)(e)?`import requests

response = requests.post(
    ${JSON.stringify(`${i}/v1/systemone`)},  # Your LiteLLM Proxy URL
    headers={${JSON.stringify(r)}: "Bearer your_api_key"},
    json={
        "model": ${JSON.stringify(a)},
        "state": "I was charged twice for my subscription this month.",
        "questions": {
            "wants_refund": {
                "type": "noul",
                "instructions": "Is the customer asking for money back?"
            }
        }
    }
)

print(response.json()["answers"])`:`import openai

client = openai.OpenAI(
    api_key="your_api_key",
    base_url=${JSON.stringify(i)}  # Your LiteLLM Proxy URL
)

response = client.chat.completions.create(
    model=${JSON.stringify(a)},
    messages=[
        {
            "role": "user",
            "content": "Hello, how are you?"
        }
    ]
)

print(response.choices[0].message.content)`}])},423680,276701,e=>{"use strict";var t=e.i(843476);let i="inline-flex h-9 shrink-0 items-center justify-center gap-1 rounded-md px-2 text-sm font-medium leading-none text-foreground outline-none transition-colors hover:bg-accent focus-visible:ring-3 focus-visible:ring-ring/50 ";e.s(["f",0,i],276701);var a=e.i(664659),r=e.i(322831);let l="https://docs.litellm.ai/docs/",n=()=>(0,t.jsx)(a.f,{className:"pointer-events-none size-2.5 opacity-0","aria-hidden":!0});e.s(["k",0,l,"E",0,()=>{let{t:e}=(0,r.f)();return(0,t.jsxs)("a",{href:l,target:"_blank",rel:"noopener noreferrer",className:i,children:[e("shell.docsLink.label"),(0,t.jsx)(n,{})]})}],423680)},455880,e=>{"use strict";var t=e.i(843476),i=e.i(475254);let a=(0,i.f)("moon",[["path",{d:"M12 3a6 6 0 0 0 9 9 9 9 0 1 1-9-9Z",key:"a7tn18"}]]),r=(0,i.f)("sun",[["circle",{cx:"12",cy:"12",r:"4",key:"4exip2"}],["path",{d:"M12 2v2",key:"tus03m"}],["path",{d:"M12 20v2",key:"1lh1kg"}],["path",{d:"m4.93 4.93 1.41 1.41",key:"149t6j"}],["path",{d:"m17.66 17.66 1.41 1.41",key:"ptbguv"}],["path",{d:"M2 12h2",key:"1t8f8n"}],["path",{d:"M20 12h2",key:"1q8mjw"}],["path",{d:"m6.34 17.66-1.41 1.41",key:"1m8zz5"}],["path",{d:"m19.07 4.93-1.41 1.41",key:"1shlcs"}]]);var l=e.i(363178),n=e.i(271645),o=e.i(322831),s=e.i(519455);let d=()=>()=>{};function u(){let{t:e}=(0,o.f)(),{setTheme:t,resolvedTheme:i}=(0,l.useTheme)(),a=n.default.useSyncExternalStore(d,()=>!0,()=>!1)&&"dark"===i,r=e(a?"themeToggle.switchToLight":"themeToggle.switchToDark");return{isDark:a,label:r,toggleTheme:()=>t(a?"light":"dark")}}e.s(["U",0,()=>{let{isDark:e,label:i,toggleTheme:l}=u();return(0,t.jsx)(s.K,{variant:"ghost",size:"icon-sm","aria-label":i,title:i,className:"text-muted-foreground",onClick:l,children:e?(0,t.jsx)(a,{}):(0,t.jsx)(r,{})})},"X",0,u],455880)},909947,e=>{"use strict";var t=e.i(865361);e.s(["f",0,e=>{let i,{apiKeySource:a,accessToken:r,apiKey:l,inputMessage:n,chatHistory:o,selectedTags:s,selectedVectorStores:d,selectedGuardrails:u,selectedPolicies:p,selectedVoice:c,endpointType:m,selectedModel:g,selectedSdk:f,proxySettings:h,customHeaders:_}=e,b="session"===a?r:l,v=window.location.origin,y=h?.LITELLM_UI_API_DOC_BASE_URL;y&&y.trim()?v=y:h?.PROXY_BASE_URL&&(v=h.PROXY_BASE_URL);let x=n||"Your prompt here",w=x.replace(/\\/g,"\\\\").replace(/"/g,'\\"').replace(/\n/g,"\\n"),$=o.filter(e=>!e.isImage).map(({role:e,content:t})=>({role:e,content:t})),k={};s.length>0&&(k.tags=s),d.length>0&&(k.vector_stores=d),u.length>0&&(k.guardrails=u),p.length>0&&(k.policies=p);let j=g||"your-model-name",P=_&&Object.keys(_).length>0?`,
	default_headers=${JSON.stringify(_,null,2).replace(/\n/g,"\n	")}`:"",S="azure"===f?`import openai

client = openai.AzureOpenAI(
	api_key="${b||"YOUR_LITELLM_API_KEY"}",
	azure_endpoint="${v}",
	api_version="2024-02-01"${P}
)`:`import openai

client = openai.OpenAI(
	api_key="${b||"YOUR_LITELLM_API_KEY"}",
	base_url="${v}"${P}
)`;switch(m){case t.Q.CHAT:{let e=Object.keys(k).length>0,t="";if(e){let e=JSON.stringify({metadata:k},null,2).split("\n").map(e=>" ".repeat(4)+e).join("\n").trim();t=`,
    extra_body=${e}`}let a=$.length>0?$:[{role:"user",content:x}];i=`
import base64

# Helper function to encode images to base64
def encode_image(image_path):
    with open(image_path, "rb") as image_file:
        return base64.b64encode(image_file.read()).decode('utf-8')

# Example with text only
response = client.chat.completions.create(
    model="${j}",
    messages=${JSON.stringify(a,null,4)}${t}
)

print(response)

# Example with image or PDF (uncomment and provide file path to use)
# base64_file = encode_image("path/to/your/file.jpg")  # or .pdf
# response_with_file = client.chat.completions.create(
#     model="${j}",
#     messages=[
#         {
#             "role": "user",
#             "content": [
#                 {
#                     "type": "text",
#                     "text": "${w}"
#                 },
#                 {
#                     "type": "image_url",
#                     "image_url": {
#                         "url": f"data:image/jpeg;base64,{base64_file}"  # or data:application/pdf;base64,{base64_file}
#                     }
#                 }
#             ]
#         }
#     ]${t}
# )
# print(response_with_file)
`;break}case t.Q.RESPONSES:{let e=Object.keys(k).length>0,t="";if(e){let e=JSON.stringify({metadata:k},null,2).split("\n").map(e=>" ".repeat(4)+e).join("\n").trim();t=`,
    extra_body=${e}`}let a=$.length>0?$:[{role:"user",content:x}];i=`
import base64

# Helper function to encode images to base64
def encode_image(image_path):
    with open(image_path, "rb") as image_file:
        return base64.b64encode(image_file.read()).decode('utf-8')

# Example with text only
response = client.responses.create(
    model="${j}",
    input=${JSON.stringify(a,null,4)}${t}
)

print(response.output_text)

# Example with image or PDF (uncomment and provide file path to use)
# base64_file = encode_image("path/to/your/file.jpg")  # or .pdf
# response_with_file = client.responses.create(
#     model="${j}",
#     input=[
#         {
#             "role": "user",
#             "content": [
#                 {"type": "input_text", "text": "${w}"},
#                 {
#                     "type": "input_image",
#                     "image_url": f"data:image/jpeg;base64,{base64_file}",  # or data:application/pdf;base64,{base64_file}
#                     "detail": "auto",
#                 },
#             ],
#         }
#     ]${t}
# )
# print(response_with_file.output_text)
`;break}case t.Q.IMAGE:i="azure"===f?`
# NOTE: The Azure SDK does not have a direct equivalent to the multi-modal 'responses.create' method shown for OpenAI.
# This snippet uses 'client.images.generate' and will create a new image based on your prompt.
# It does not use the uploaded image, as 'client.images.generate' does not support image inputs in this context.
import os
import requests
import json
import time
from PIL import Image

result = client.images.generate(
	model="${j}",
	prompt="${n}",
	n=1
)

json_response = json.loads(result.model_dump_json())

# Set the directory for the stored image
image_dir = os.path.join(os.curdir, 'images')

# If the directory doesn't exist, create it
if not os.path.isdir(image_dir):
	os.mkdir(image_dir)

# Initialize the image path
image_filename = f"generated_image_{int(time.time())}.png"
image_path = os.path.join(image_dir, image_filename)

try:
	# Retrieve the generated image
	if json_response.get("data") && len(json_response["data"]) > 0 && json_response["data"][0].get("url"):
			image_url = json_response["data"][0]["url"]
			generated_image = requests.get(image_url).content
			with open(image_path, "wb") as image_file:
					image_file.write(generated_image)

			print(f"Image saved to {image_path}")
			# Display the image
			image = Image.open(image_path)
			image.show()
	else:
			print("Could not find image URL in response.")
			print("Full response:", json_response)
except Exception as e:
	print(f"An error occurred: {e}")
	print("Full response:", json_response)
`:`
import base64
import os
import time
import json
from PIL import Image
import requests

# Helper function to encode images to base64
def encode_image(image_path):
	with open(image_path, "rb") as image_file:
			return base64.b64encode(image_file.read()).decode('utf-8')

# Helper function to create a file (simplified for this example)
def create_file(image_path):
	# In a real implementation, this would upload the file to OpenAI
	# For this example, we'll just return a placeholder ID
	return f"file_{os.path.basename(image_path).replace('.', '_')}"

# The prompt entered by the user
prompt = "${w}"

# Encode images to base64
base64_image1 = encode_image("body-lotion.png")
base64_image2 = encode_image("soap.png")

# Create file IDs
file_id1 = create_file("body-lotion.png")
file_id2 = create_file("incense-kit.png")

response = client.responses.create(
	model="${j}",
	input=[
			{
					"role": "user",
					"content": [
							{"type": "input_text", "text": prompt},
							{
									"type": "input_image",
									"image_url": f"data:image/jpeg;base64,{base64_image1}",
									"detail": "auto",
							},
							{
									"type": "input_image",
									"image_url": f"data:image/jpeg;base64,{base64_image2}",
									"detail": "auto",
							},
							{
									"type": "input_image",
									"file_id": file_id1,
									"detail": "auto",
							},
							{
									"type": "input_image",
									"file_id": file_id2,
									"detail": "auto",
							}
					],
			}
	],
	tools=[{"type": "image_generation"}],
)

# Process the response
image_generation_calls = [
	output
	for output in response.output
	if output.type == "image_generation_call"
]

image_data = [output.result for output in image_generation_calls]

if image_data:
	image_base64 = image_data[0]
	image_filename = f"edited_image_{int(time.time())}.png"
	with open(image_filename, "wb") as f:
			f.write(base64.b64decode(image_base64))
	print(f"Image saved to {image_filename}")
else:
	# If no image is generated, there might be a text response with an explanation
	text_response = [output.text for output in response.output if hasattr(output, 'text')]
	if text_response:
			print("No image generated. Model response:")
			print("\\n".join(text_response))
	else:
			print("No image data found in response.")
	print("Full response for debugging:")
	print(response)
`;break;case t.Q.IMAGE_EDITS:i="azure"===f?`
import base64
import os
import time
import json
from PIL import Image
import requests

# Helper function to encode images to base64
def encode_image(image_path):
	with open(image_path, "rb") as image_file:
			return base64.b64encode(image_file.read()).decode('utf-8')

# The prompt entered by the user
prompt = "${w}"

# Encode images to base64
base64_image1 = encode_image("body-lotion.png")
base64_image2 = encode_image("soap.png")

# Create file IDs
file_id1 = create_file("body-lotion.png")
file_id2 = create_file("incense-kit.png")

response = client.responses.create(
	model="${j}",
	input=[
			{
					"role": "user",
					"content": [
							{"type": "input_text", "text": prompt},
							{
									"type": "input_image",
									"image_url": f"data:image/jpeg;base64,{base64_image1}",
									"detail": "auto",
							},
							{
									"type": "input_image",
									"image_url": f"data:image/jpeg;base64,{base64_image2}",
									"detail": "auto",
							},
							{
									"type": "input_image",
									"file_id": file_id1,
									"detail": "auto",
							},
							{
									"type": "input_image",
									"file_id": file_id2,
									"detail": "auto",
							}
					],
			}
	],
	tools=[{"type": "image_generation"}],
)

# Process the response
image_generation_calls = [
	output
	for output in response.output
	if output.type == "image_generation_call"
]

image_data = [output.result for output in image_generation_calls]

if image_data:
	image_base64 = image_data[0]
	image_filename = f"edited_image_{int(time.time())}.png"
	with open(image_filename, "wb") as f:
			f.write(base64.b64decode(image_base64))
	print(f"Image saved to {image_filename}")
else:
	# If no image is generated, there might be a text response with an explanation
	text_response = [output.text for output in response.output if hasattr(output, 'text')]
	if text_response:
			print("No image generated. Model response:")
			print("\\n".join(text_response))
	else:
			print("No image data found in response.")
	print("Full response for debugging:")
	print(response)
`:`
import base64
import os
import time

# Helper function to encode images to base64
def encode_image(image_path):
	with open(image_path, "rb") as image_file:
			return base64.b64encode(image_file.read()).decode('utf-8')

# Helper function to create a file (simplified for this example)
def create_file(image_path):
	# In a real implementation, this would upload the file to OpenAI
	# For this example, we'll just return a placeholder ID
	return f"file_{os.path.basename(image_path).replace('.', '_')}"

# The prompt entered by the user
prompt = "${w}"

# Encode images to base64
base64_image1 = encode_image("body-lotion.png")
base64_image2 = encode_image("soap.png")

# Create file IDs
file_id1 = create_file("body-lotion.png")
file_id2 = create_file("incense-kit.png")

response = client.responses.create(
	model="${j}",
	input=[
			{
					"role": "user",
					"content": [
							{"type": "input_text", "text": prompt},
							{
									"type": "input_image",
									"image_url": f"data:image/jpeg;base64,{base64_image1}",
									"detail": "auto",
							},
							{
									"type": "input_image",
									"image_url": f"data:image/jpeg;base64,{base64_image2}",
									"detail": "auto",
							},
							{
									"type": "input_image",
									"file_id": file_id1,
									"detail": "auto",
							},
							{
									"type": "input_image",
									"file_id": file_id2,
									"detail": "auto",
							}
					],
			}
	],
	tools=[{"type": "image_generation"}],
)

# Process the response
image_generation_calls = [
	output
	for output in response.output
	if output.type == "image_generation_call"
]

image_data = [output.result for output in image_generation_calls]

if image_data:
	image_base64 = image_data[0]
	image_filename = f"edited_image_{int(time.time())}.png"
	with open(image_filename, "wb") as f:
			f.write(base64.b64decode(image_base64))
	print(f"Image saved to {image_filename}")
else:
	# If no image is generated, there might be a text response with an explanation
	text_response = [output.text for output in response.output if hasattr(output, 'text')]
	if text_response:
			print("No image generated. Model response:")
			print("\\n".join(text_response))
	else:
			print("No image data found in response.")
	print("Full response for debugging:")
	print(response)
`;break;case t.Q.EMBEDDINGS:i=`
response = client.embeddings.create(
	input="${n||"Your string here"}",
	model="${j}",
	encoding_format="base64" # or "float"
)

print(response.data[0].embedding)
`;break;case t.Q.TRANSCRIPTION:i=`
# Open the audio file
audio_file = open("path/to/your/audio/file.mp3", "rb")

# Make the transcription request
response = client.audio.transcriptions.create(
	model="${j}",
	file=audio_file${n?`,
	prompt="${n.replace(/\\/g,"\\\\").replace(/"/g,'\\"')}"`:""}
)

print(response.text)
`;break;case t.Q.SPEECH:i=`
# Make the text-to-speech request
response = client.audio.speech.create(
	model="${j}",
	input="${n||"Your text to convert to speech here"}",
	voice="${c}"  # Options: alloy, ash, ballad, coral, echo, fable, nova, onyx, sage, shimmer
)

# Save the audio to a file
output_filename = "output_speech.mp3"
response.stream_to_file(output_filename)
print(f"Audio saved to {output_filename}")

# Optional: Customize response format and speed
# response = client.audio.speech.create(
#     model="${j}",
#     input="${n||"Your text to convert to speech here"}",
#     voice="alloy",
#     response_format="mp3",  # Options: mp3, opus, aac, flac, wav, pcm
#     speed=1.0  # Range: 0.25 to 4.0
# )
# response.stream_to_file("output_speech.mp3")
`;break;default:i="\n# Code generation for this endpoint is not implemented yet."}return`${S}
${i}`}])},583408,e=>{"use strict";var t=e.i(843476),i=e.i(555436),a=e.i(322831),r=e.i(519455),l=e.i(950594),n=e.i(967489);e.s(["f",0,function({search:e,tag:o,scan:s,tags:d,active:u,setSearch:p,setTag:c,setScan:m,clear:g}){let{t:f}=(0,a.f)(),h=[{value:"",label:f("skills.filters.allTags")},...[...new Set([...d,...o?[o]:[]])].map(e=>({value:e,label:e}))],_=[{value:"all",label:f("skills.filters.allScans")},{value:"yes",label:f("skills.filters.scanned")},{value:"no",label:f("skills.filters.notScanned")}];return(0,t.jsxs)("div",{className:"flex flex-wrap items-center gap-2",children:[(0,t.jsxs)(l.H,{className:"w-full sm:w-80",children:[(0,t.jsx)(l.B,{children:(0,t.jsx)(i.f,{className:"size-4"})}),(0,t.jsx)(l.M,{"aria-label":f("skills.filters.search"),placeholder:f("skills.filters.search"),value:e,onChange:e=>p(e.target.value)})]}),(0,t.jsxs)(n.d,{items:h,value:o,onValueChange:e=>c(e??""),children:[(0,t.jsx)(n.P,{className:"w-44","aria-label":f("skills.filters.tag"),children:(0,t.jsx)(n.U,{})}),(0,t.jsx)(n.r,{children:h.map(e=>(0,t.jsx)(n.T,{value:e.value,children:e.label},e.value))})]}),(0,t.jsxs)(n.d,{items:_,value:s,onValueChange:e=>m("yes"===e||"no"===e?e:"all"),children:[(0,t.jsx)(n.P,{className:"w-48","aria-label":f("skills.table.columns.securityScan"),children:(0,t.jsx)(n.U,{})}),(0,t.jsx)(n.r,{children:_.map(e=>(0,t.jsx)(n.T,{value:e.value,children:e.label},e.value))})]}),u&&(0,t.jsx)(r.K,{variant:"ghost",size:"sm",onClick:g,children:f("skills.filters.clear")})]})}])},594107,e=>{"use strict";var t=e.i(843476),i=e.i(494862);e.i(622826);var a=e.i(200208),r=e.i(112179),l=e.i(487486),n=e.i(201787),o=e.i(617885);let s={created_by:"skills.table.columns.createdBy",approved_by:"skills.table.columns.approvedBy"};e.s(["f",0,function(e={}){return[{id:"download_count",accessorKey:"download_count",header:({column:e})=>(0,t.jsx)(i.v,{column:e,title:n.f.t("skills.table.columns.downloads")}),size:120,sortUndefined:"last",accessorFn:e=>e.download_count??void 0,cell:({row:e})=>(0,t.jsx)("span",{className:"tabular-nums",children:e.original.download_count?.toLocaleString(n.f.language)??"—"})},{id:"keywords",header:n.f.t("skills.table.columns.tags"),size:180,enableSorting:!1,cell:({row:e})=>(0,t.jsx)("div",{className:"flex max-w-52 flex-wrap gap-1",children:e.original.keywords?.length?e.original.keywords.map(e=>(0,t.jsx)(l.f,{variant:"secondary",children:e},e)):"—"})},...["created_by","approved_by"].map(a=>({id:a,accessorKey:a,size:190,enableSorting:!0,header:({column:e})=>(0,t.jsx)(i.v,{column:e,title:(0,t.jsx)("span",{title:n.f.t("skills.table.identitySortHelp"),children:n.f.t(s[a])})}),cell:({row:i})=>(0,t.jsx)("span",{className:"block max-w-48 truncate text-xs",title:i.original[a]??void 0,children:(0,o.b)(i.original[a],e)||n.f.t("skills.table.notRecorded")})})),...["created_at","updated_at"].map(e=>({id:e,accessorKey:e,size:140,enableSorting:!0,accessorFn:t=>t[e]?new Date(t[e]).getTime():void 0,sortUndefined:"last",header:({column:a})=>(0,t.jsx)(i.v,{column:a,title:n.f.t("created_at"===e?"skills.table.columns.createdAt":"skills.table.columns.updatedAt")}),cell:({row:i})=>(0,t.jsx)(a.S,{value:i.original[e],precision:"date"})})),{id:"security_scan_passed",accessorKey:"security_scan_passed",size:130,enableSorting:!0,header:({column:e})=>(0,t.jsx)(i.v,{column:e,title:(0,t.jsx)("span",{title:n.f.t("skills.table.scanHelp"),children:n.f.t("skills.table.columns.securityScan")})}),cell:({row:e})=>(0,t.jsx)("span",{title:n.f.t("skills.table.scanHelp"),children:(0,t.jsx)(r.f,{tone:"neutral",label:n.f.t(e.original.security_scan_passed?"skills.table.publicYes":"skills.table.publicNo")})})}]}])},209261,e=>{"use strict";var t=e.i(201787);let i=/^[a-zA-Z0-9][a-zA-Z0-9._-]*(\/[a-zA-Z0-9][a-zA-Z0-9._-]*)*$/,a=e=>e.trim().replace(/\/+$/,""),r="github.com",l=/\.zip$/i,n=/^[0-9a-fA-F]{64}$/,o=/^\d{1,3}(\.\d{1,3}){3}$/,s=/^[A-Za-z0-9-]+$/,d=/^[A-Za-z0-9._-]+$/,u=/^https?:\/\//i,p="ssh://",c=/^([a-z0-9._-]+)@([^:/@]+):(?!\/)(.+)$/i,m=e=>`${e.protocol}//${e.host}${e.pathname.replace(/\/+$/,"")}`,g=e=>e.pathname.split("/").filter(e=>""!==e),f=e=>{try{return new URL(e)}catch{return null}},h=e=>e.hostname.includes(".")&&!e.hostname.startsWith("[")&&!o.test(e.hostname),_=e=>{let t=e.trim();if(""===t||t.startsWith("//"))return null;let i=f(/^[a-z][a-z0-9+.-]*:\/\//i.test(t)?t:`https://${t}`),a=!!(i&&"https:"===i.protocol&&h(i)),r=!!(i&&(""!==i.username||""!==i.password));return i&&a&&!r?i:null},b=e=>{let t=e.split("/").filter(e=>""!==e);return t[t.length-1]??""},v=e=>e.toLowerCase().replace(/[^a-z0-9-]+/g,"-").replace(/-+/g,"-").replace(/^-+|-+$/g,""),y=(e,t)=>{let i=t?.trim();return e&&i?{...e,parsed:{...e.parsed,.../^[a-fA-F0-9]{40}$/.test(i)?{sha:i.toLowerCase()}:{ref:i}},label:`${e.label} (${i})`}:e},x=(e,t,i,r)=>{if(!e.length)return null;try{let l=i?.trim()||decodeURIComponent(e[0]),n=i?.trim()?e.findIndex((t,i)=>decodeURIComponent(e.slice(0,i+1).join("/"))===l)+1:1;if(!n||"blob"===t&&e.length===n)return null;let o=e.slice(n,"blob"===t?-1:void 0).map(decodeURIComponent).join("/"),s="blob"===t?decodeURIComponent(e[e.length-1]):void 0,d=!!(o||s);return{ref:l,path:d?o:a(r??""),pathFromUrl:d,fileFromUrl:s}}catch{return null}},w=(e,l,n,o="reference")=>{var u,p,c;let m,f,h=g(e);if(h.length<2)return null;let _=h[0],w=h[1].replace(/\.git$/,"");if(!s.test(_)||!d.test(w))return null;let $=`${_}/${w}`,{repoUrl:k,repoPreview:j}=(u=e,p=$,c=w,m=u.host.replace(/^www\./,""),f=`${u.protocol}//${m}/${p}`,m===r?{repoUrl:f,repoPreview:{parsed:{source:"github",repo:p},label:t.f.t("claudeCodePlugins.sources.githubRepo",{repo:p}),suggestedName:v(c)}}:{repoUrl:f,repoPreview:{parsed:{source:"url",url:f},label:t.f.t("claudeCodePlugins.sources.gitRepo",{kind:"Git",url:f}),suggestedName:v(c)}}),P=h[2],S="tree"===P||"blob"===P?x(h.slice(3),P,n,l):void 0;if(null===S||void 0===S&&2!==h.length)return null;let z=S?.path??a(l??"");return"reference"===o&&z&&!i.test(z)?null:y({...z?{parsed:{source:"git-subdir",url:k,path:z},label:t.f.t("claudeCodePlugins.sources.githubSubdir",{repo:$,path:z}),suggestedName:v(b(z))}:j,...S?{pathFromUrl:S.pathFromUrl,fileFromUrl:S.fileFromUrl}:{}},S?.ref??n)},$=(e,r,l,n)=>{let o=a(n??"");return""!==o?i.test(o)?{parsed:{source:"git-subdir",url:r,path:o},label:t.f.t("claudeCodePlugins.sources.gitSubdir",{kind:e,url:r,path:o}),suggestedName:v(b(o))}:null:{parsed:{source:"url",url:r},label:t.f.t("claudeCodePlugins.sources.gitRepo",{kind:e,url:r}),suggestedName:v(l)}},k=(e,t)=>{if(g(e).length<2)return null;let i=b(e.pathname).replace(/\.git$/,"");return $("Git",m(e),i,t)},j=(e,t,i)=>{let a=g(e),r=a.findIndex((e,t)=>"-"===e&&["tree","blob"].includes(a[t+1])),l=a[r+1];if(r<2||"tree"!==l&&"blob"!==l)return null;let n=x(a.slice(r+2),l,i,t);if(!n)return null;let o=$("Git",`${e.protocol}//${e.host.replace(/^www\./,"")}/${a.slice(0,r).join("/")}`,a[r-1].replace(/\.git$/,""),n.path);return y(o?{...o,pathFromUrl:n.pathFromUrl,fileFromUrl:n.fileFromUrl}:null,n.ref)},P=new Set([r,"gitlab.com","skills.sh"]),S=e=>{let t=_(e);if(!t||l.test(t.pathname))return null;let i=t.hostname.replace(/^www\./,""),a=P.has(i);if(a&&t.port&&"443"!==t.port||g(t).length<2)return null;let r=a?i:t.host;return f(`${t.protocol}//${r}${t.pathname}${t.search}${t.hash}`)},z="<your-litellm-key>",M=e=>!!e&&""!==e.trim()&&/^[a-z0-9-]+$/.test(e);e.s(["i",0,z,"x",0,e=>{let t=S(e);return t?.host==="skills.sh"?["import"]:t?["register","import"]:["register"]},"U",0,(e,t)=>JSON.stringify({extraKnownMarketplaces:{litellm:{source:{source:"url",url:`${e}/claude-code/marketplace.json`,...t?{headers:{Authorization:`Bearer ${z}`}}:{}}}}},null,2),"a",0,e=>`/plugin install ${e.name}@litellm`,"v",0,(e,t,i,a)=>{if("archive"!==t.source||!M(e)||t.sha256&&!n.test(t.sha256))return null;let r=t.sha256?`/claude-code/plugins/${e}/archive/${t.sha256}.zip`:`/skill-hub/skills/${e}/archive`;try{let e=new URL(`${i.replace(/\/+$/,"")}${r}`,a);return/^https?:$/.test(e.protocol)&&t.url===e.href?r:null}catch{return null}},"_",0,e=>"github"===e.source&&e.repo?t.f.t("claudeCodePlugins.sources.githubDisplay",{repo:e.repo}):"git-subdir"===e.source&&e.url&&e.path?`${e.url} @ ${e.path}`:("url"===e.source||"archive"===e.source)&&e.url?e.url:t.f.t("claudeCodePlugins.sources.unknown"),"E",0,e=>{if(!["github","url","git-subdir","archive"].includes(e.source))return null;let t="github"===e.source?e.repo&&`https://github.com/${e.repo}`:e.url;if(!t||!u.test(t))return null;if("archive"===e.source)return t;let i=f(t),a=i&&i.hostname.replace(/^www\./,"");if(!i||a!==r&&"gitlab.com"!==a)return t;let l=g(i);if(!(a===r?2===l.length:l.length>=2&&!l.includes("-")))return t;let n=m(i).replace(/\.git$/,""),o=e.sha||e.ref;if(!o)return n;let s="git-subdir"===e.source&&e.path?`/${e.path.split("/").map(encodeURIComponent).join("/")}`:"";return`${n}/${a===r?"tree":"-/tree"}/${encodeURIComponent(o)}${s}`},"J",0,e=>{let t=S(e);return!!t&&!P.has(t.hostname.replace(/^www\./,""))},"r",0,e=>!e||/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(e),"R",0,e=>!e||/^\d+\.\d+\.\d+(-[a-zA-Z0-9.-]+)?(\+[a-zA-Z0-9.-]+)?$/.test(e),"b",0,e=>""===e.trim()||n.test(e.trim()),"D",0,e=>e&&""!==e.trim()?e.split(",").map(e=>e.trim()).filter(e=>""!==e):[],"C",0,(e,t,i,a)=>{let l,n,o,s="string"==typeof a?a:a?.skill,u="string"==typeof a?void 0:a?.gitHost,p=S(e);if(!p||p.search||p.hash)return null;let c=p.hostname.replace(/^www\./,"");if("skills.sh"===c){var m;try{let e=p.pathname.replace(/^\/+|\/+$/g,"").split("/").map(decodeURIComponent);if(3!==e.length||e.slice(0,2).some(e=>!d.test(e)))return null;let a=e[2];if(!a)return null;return{selection:{url:p.href,...i?.trim()?{ref:i.trim()}:{},...t?.trim()?{path:t.trim()}:{}},preview:null,skillFromUrl:a}}catch{return null}}let g=((e,t,i)=>{let{path:a,ref:l,gitHost:n}=i,o=P.has(t)?void 0:n,s=/\/-\/(?:tree|blob)(?:\/|$)/.test(e.pathname);return s&&"github"===o?null:t===r||"github"===o?w(e,a,l,"portable"):s?j(e,a,l):y(k(e,a),l)})(p,c,{path:t,ref:i,gitHost:u});return!g||g.fileFromUrl&&"SKILL.md"!==g.fileFromUrl?null:{selection:(m={skill:s,gitHost:!P.has(c)&&u?u:void 0},n=(l=g.parsed).sha??l.ref,o={url:"github"===l.source?`https://github.com/${l.repo}`:l.url??p.href},m.skill?.trim()&&(o.skill=m.skill.trim()),n&&(o.ref=n),(l.path||g.fileFromUrl)&&(o.path=l.path??""),m.gitHost&&(o.git_host=m.gitHost),o),preview:g}},"Z",0,(e,i,a)=>{let n=((e,t)=>{let i=e.trim(),a=c.exec(i),r=a?`${p}${a[1]}@${a[2]}/${a[3]}`:i;if(!r.toLowerCase().startsWith(p))return null;let l=f(r),n=!!(l&&""!==l.username&&""===l.password);if(!l||!n||!h(l))return null;let o=r.indexOf("/",p.length);return -1===o||l.pathname!==r.slice(o)||g(l).length<2?null:$("SSH",i,b(l.pathname).replace(/\.git$/i,""),t)})(e,i);if(n)return y(n,a);let o=_(e);if(!o)return null;let s=o.hostname.replace(/^www\./,"");if(s===r&&["tree","blob"].includes(g(o)[2]))return w(o,i,a);if("gitlab.com"===s&&/\/-\/(?:tree|blob)(?:\/|$)/.test(o.pathname))return j(o,i,a);if(l.test(o.pathname))return{parsed:{source:"archive",url:o.href},label:t.f.t("claudeCodePlugins.sources.zipArchive",{location:`${o.host}${o.pathname}`}),suggestedName:v(b(o.pathname).replace(l,""))};return s===r?w(o,i,a):y(k(o,i),a)},"c",0,(e,t)=>!!(e?.pathFromUrl&&e.parsed.path&&!(t.trim()||e.parsed.sha||e.parsed.ref?.includes("/"))),"e",0,M])},962600,e=>{"use strict";var t=e.i(438847),i=e.i(45570),a=e.i(899426);let r=["name","download_count","created_at","updated_at","created_by","approved_by","security_scan_passed"],l={keyPrefix:"skills_",defaultPageSize:50,maxPageSize:100,sortFields:r,defaultSort:{id:"name",desc:!1},filterColumns:[]},n={tag:t.d.withDefault(""),scan:(0,t.b)(["all","yes","no"]).withDefault("all")},o={urlKeys:{tag:"skills_filter_tag",scan:"skills_filter_scan"}};e.s(["O",0,r,"W",0,function(e,t){let i=(0,a.h)(t.search,[e.name,e.description,e.domain,e.namespace,e.created_by,e.approved_by,e.published_by,...e.keywords??[]]),r=!t.tag||(e.keywords??[]).some(e=>e.toLowerCase()===t.tag.toLowerCase()),l="all"===t.scan||!!e.security_scan_passed==("yes"===t.scan);return i&&r&&l},"n",0,function(e){return{sort_by:r.find(t=>t===e[0]?.id)??"name",sort_order:e[0]?.desc?"desc":"asc"}},"f",0,function(e){return[...new Set(e.flatMap(e=>e.keywords??[]))].sort((e,t)=>e.localeCompare(t))},"a",0,function(e=r){let a=(0,i.f)({...l,sortFields:e}),[s,d]=(0,t.i)(n,o),u=e=>{d(e),a.onPaginationChange({...a.pagination,pageIndex:0})};return{...a,...s,setTag:e=>u({tag:e}),setScan:e=>u({scan:e}),clear:()=>{u(null),a.setSearch("")},active:!!(a.search.trim()||s.tag||"all"!==s.scan)}}])},33355,e=>{"use strict";var t=e.i(843476),i=e.i(322831),a=e.i(418371),r=e.i(916925),l=e.i(196631),n=e.i(784774),o=e.i(201787);let s=["standard","flex","balanced","priority","ultrafast","batches"],d={standard:"deploymentPricing.tiers.standard",flex:"deploymentPricing.tiers.flex",balanced:"deploymentPricing.tiers.balanced",priority:"deploymentPricing.tiers.priority",ultrafast:"deploymentPricing.tiers.ultrafast",batches:"deploymentPricing.tiers.batches"},u=["token","second","image","pixel","character","query","request"],p=["input","cache_read","explicit_cache_read","cache_write","output"],c=["","text","image","audio","video","reasoning"],m=/^(.+)_(flex|balanced|priority|ultrafast|batches)$/,g=/^(.+)_above_(\d+)k_tokens$/,f=/^(.+)_above_(\d+hr)$/,h=/^(input|output)_cost_per_(?:(text|image|audio|video|reasoning)_(?:per_)?)?([a-z]+)$/,_=/^(explicit_)?cache_(read|creation)_input_(?:(image|audio)_)?token_cost$/,b=(e,t)=>{let i=t.exec(e);return i?[i[1],i[2]]:[e,null]},v={start:{input:"deploymentPricing.charges.input",cache_read:"deploymentPricing.charges.cacheRead",explicit_cache_read:"deploymentPricing.charges.explicitCacheRead",cache_write:"deploymentPricing.charges.cacheWrite",output:"deploymentPricing.charges.output"},inline:{input:"deploymentPricing.chargesInline.input",cache_read:"deploymentPricing.chargesInline.cacheRead",explicit_cache_read:"deploymentPricing.chargesInline.explicitCacheRead",cache_write:"deploymentPricing.chargesInline.cacheWrite",output:"deploymentPricing.chargesInline.output"}},y={start:{text:"deploymentPricing.modalities.text",image:"deploymentPricing.modalities.image",audio:"deploymentPricing.modalities.audio",video:"deploymentPricing.modalities.video",reasoning:"deploymentPricing.modalities.reasoning"},inline:{text:"deploymentPricing.modalitiesInline.text",image:"deploymentPricing.modalitiesInline.image",audio:"deploymentPricing.modalitiesInline.audio",video:"deploymentPricing.modalitiesInline.video",reasoning:"deploymentPricing.modalitiesInline.reasoning"}},x={token:"deploymentPricing.units.token",second:"deploymentPricing.units.second",image:"deploymentPricing.units.image",pixel:"deploymentPricing.units.pixel",character:"deploymentPricing.units.character",query:"deploymentPricing.units.query",request:"deploymentPricing.units.request"},w=({charge:e,modality:t},i)=>t?o.f.t("deploymentPricing.withModality",{modality:o.f.t(y[i][t]),charge:o.f.t(v.inline[e])}):o.f.t(v[i][e]),$=(e,t)=>e.cacheDuration?o.f.t("deploymentPricing.withCacheDuration",{charge:w(e,t),duration:e.cacheDuration}):w(e,t),k=e=>o.f.t(x[e]),j=e=>o.f.t("deploymentPricing.rowLabel",{charge:$(e,"start"),unit:k(e.unit)}),P=e=>[p.indexOf(e.charge),u.indexOf(e.unit),c.indexOf(e.modality),parseInt(e.cacheDuration||"0",10)],S=new Intl.NumberFormat("en-US",{style:"currency",currency:"USD",minimumFractionDigits:2,maximumFractionDigits:10,useGrouping:!1}),z=e=>0===e?o.f.t("deploymentPricing.free"):S.format(e),M=(e,t)=>z("token"===t?1e6*e:e),C=/^(.*?)_?cost_per_(.+)$/,N=/^(.+?)_cost(?:_(.+))?$/,I=e=>{let t=e.replaceAll("_"," ").trim();return t.charAt(0).toUpperCase()+t.slice(1)},O=e=>{let t=C.exec(e);if(t)return o.f.t("deploymentPricing.rowLabel",{charge:t[1]?I(t[1]):o.f.t("deploymentPricing.fallbackCost"),unit:t[2].replaceAll("_"," ")});let i=N.exec(e);return i?I([i[1],i[2]].filter(Boolean).join(" ")):I(e)},H=e=>"price"===e.cost.kind,A=e=>Object.entries(e).map(([e,t])=>({key:e,value:t,cost:(e=>{let[t,i]=b(e,m),[a,r]=b(t,g),[l,n]=b(a,f),o=(e=>{let t=h.exec(e);if(t){let[,e,i="",a]=t;return u.includes(a)?{charge:e,modality:i,unit:a}:null}let i=_.exec(e);if(i){let[,e,t,a=""]=i;return"creation"===t?e?null:{charge:"cache_write",modality:a,unit:"token"}:{charge:e?"explicit_cache_read":"cache_read",modality:a,unit:"token"}}return null})(l);return o?{kind:"price",...o,cacheDuration:n??"",threshold:null===r?null:1e3*Number(r),tier:i??"standard"}:{kind:"unknown",key:e}})(e)})),L=(e,t)=>e.filter((i,a)=>e.findIndex(e=>t(e)===t(i))===a),E=(e,t)=>{let i,a;return i=P(e.cost),a=P(t.cost),i.reduce((e,t,i)=>e||t-a[i],0)},U=e=>e>=1e6?`${+(e/1e6).toFixed(1)}M`:e>=1e3?`${+(e/1e3).toFixed(1)}K`:String(e),T=({cost:e,value:t})=>{let i=$(e,"inline"),a=M(t,e.unit);return"token"===e.unit?o.f.t("deploymentPricing.tierPrice",{price:a,charge:i}):o.f.t("deploymentPricing.tierPricePerUnit",{price:a,charge:i,unit:k(e.unit)})};function R({group:e,tiers:a}){let{t:r}=(0,i.f)(),l=null===e.threshold?r("deploymentPricing.basePrices"):r("deploymentPricing.aboveThreshold",{threshold:U(e.threshold)});return(0,t.jsxs)(n.z,{"aria-label":l,children:[null!==e.threshold&&(0,t.jsx)(n.N,{className:"hover:bg-transparent",children:(0,t.jsx)(n.V,{colSpan:a.length+1,scope:"colgroup",className:"h-8 text-xs text-muted-foreground",children:l})}),e.rows.map(e=>(0,t.jsxs)(n.N,{children:[(0,t.jsx)(n.V,{scope:"row",className:"font-normal",children:e.label}),a.map(i=>(0,t.jsx)(n.d,{className:n.J,children:e.prices[i]},i))]},e.label))]})}function F({deployment:e}){let l,u,p,c,m,{t:g}=(0,i.f)(),f=(p=[...L(u=(l=A(e.costs)).filter(H),({cost:e})=>e.threshold)].map(({cost:e})=>e.threshold).sort((e,t)=>(e??0)-(t??0)),c=s.filter(e=>u.some(({cost:t})=>t.tier===e)),{tiers:c,groups:m=p.map(e=>{let t;return{threshold:e,rows:[...L(t=u.filter(({cost:t})=>t.threshold===e),({cost:e})=>j(e))].sort(E).map(({cost:e})=>({label:j(e),prices:Object.fromEntries(t.filter(t=>j(t.cost)===j(e)).map(e=>[e.cost.tier,M(e.value,e.cost.unit)]))}))}}),hasBlankCells:m.some(({rows:e})=>e.some(({prices:e})=>c.some(t=>!(t in e)))),unknown:l.filter(e=>!H(e)).map(({key:e,value:t})=>({key:e,label:O(e),price:z(t)}))}),h=e.tiered_pricing,_=(0,r.h)(e.provider).displayName;return(0,t.jsxs)("section",{"aria-label":g("deploymentPricing.providerPricing",{provider:_}),className:"flex flex-col gap-2 rounded-lg border border-border p-3",children:[(0,t.jsxs)("h4",{className:"flex items-center gap-2 text-sm font-medium",children:[(0,t.jsx)(a.f,{provider:e.provider}),_]}),f.groups.length>0&&(0,t.jsxs)(n.s,{children:[(0,t.jsx)(n.E,{children:(0,t.jsxs)(n.N,{className:"hover:bg-transparent",children:[(0,t.jsx)(n.V,{children:g("deploymentPricing.chargeColumn")}),f.tiers.map(e=>(0,t.jsx)(n.V,{className:n.J,children:g(d[e])},e))]})}),f.groups.map(e=>(0,t.jsx)(R,{group:e,tiers:f.tiers},e.threshold??"base"))]}),f.hasBlankCells&&(0,t.jsx)("p",{className:"text-xs text-muted-foreground",children:g("deploymentPricing.blankCells")}),h.length>0&&(0,t.jsxs)("div",{className:"flex flex-col gap-1 text-sm",children:[(0,t.jsx)("p",{className:"text-xs font-medium text-muted-foreground",children:g("deploymentPricing.tieredPricing")}),(0,t.jsx)("ul",{className:"flex flex-col gap-0.5 tabular-nums",children:h.map(e=>(0,t.jsx)("li",{children:(({range:[e,t],costs:i})=>{let a=A(i),r=[...[...a.filter(H)].sort(E).map(T),...a.filter(e=>!H(e)).map(({key:e,value:t})=>o.f.t("deploymentPricing.tierPrice",{price:z(t),charge:O(e).toLowerCase()}))];return o.f.t("deploymentPricing.tierRange",{low:U(e),high:U(t),prices:r.join(" / ")})})(e)},e.range.join("-")))})]}),f.unknown.length>0&&(0,t.jsx)("dl",{className:"grid grid-cols-[minmax(0,1fr)_auto] gap-x-4 gap-y-1 text-sm",children:f.unknown.map(({key:e,label:i,price:a})=>(0,t.jsxs)("div",{className:"contents",children:[(0,t.jsx)("dt",{className:"truncate",children:i}),(0,t.jsx)("dd",{className:"text-right tabular-nums",children:a})]},e))})]})}e.s(["f",0,function({deployments:e,heading:a,className:r}){let{t:n}=(0,i.f)();return e&&0!==e.length?(0,t.jsxs)("div",{className:(0,l.c)("flex flex-col gap-3",r),children:[a,e.length>1&&(0,t.jsx)("p",{className:"text-xs text-muted-foreground",children:n("deploymentPricing.deploymentCount",{count:e.length})}),e.map((e,i)=>(0,t.jsx)(F,{deployment:e},`${e.provider}-${i}`)),(0,t.jsx)("p",{className:"text-xs text-muted-foreground",children:n("deploymentPricing.requestAdjustments")})]}):null}],33355)},913761,e=>{"use strict";var t=e.i(602869),i=e.i(916925),a=e.i(735450),r=e.i(201787);let l={chat:"publicModelHub.format.modes.chat",completion:"publicModelHub.format.modes.completion",embedding:"publicModelHub.format.modes.embedding",rerank:"publicModelHub.format.modes.rerank",image_generation:"publicModelHub.format.modes.imageGeneration",image_edit:"publicModelHub.format.modes.imageEdit",audio_speech:"publicModelHub.format.modes.audioSpeech",audio_transcription:"publicModelHub.format.modes.audioTranscription",video_generation:"publicModelHub.format.modes.videoGeneration",realtime:"publicModelHub.format.modes.realtime",responses:"publicModelHub.format.modes.responses",batch:"publicModelHub.format.modes.batch",ocr:"publicModelHub.format.modes.ocr",decisions:"publicModelHub.format.modes.decisions"},n=e=>e.replaceAll("_"," ").replace(/^./,e=>e.toUpperCase()),o=new Intl.NumberFormat("en-US",{style:"currency",currency:"USD",minimumFractionDigits:2,maximumFractionDigits:4,useGrouping:!1}),s={supports_vision:"publicModelHub.format.capabilities.vision",supports_function_calling:"publicModelHub.format.capabilities.functionCalling",supports_reasoning:"publicModelHub.format.capabilities.reasoning",supports_web_search:"publicModelHub.format.capabilities.webSearch",supports_parallel_function_calling:"publicModelHub.format.capabilities.parallelFunctionCalling",supports_url_context:"publicModelHub.format.capabilities.urlContext",supports_fast_mode:"publicModelHub.format.capabilities.fastMode"},d=Object.keys(s),u=e=>{let t=d.indexOf(e);return -1===t?d.length:t},p=e=>Object.hasOwn(s,e)?r.f.t(s[e]):n(e.replace(/^supports_/,"")),c={healthy:{tone:"success",label:"publicModelHub.format.health.healthy"},unhealthy:{tone:"error",label:"publicModelHub.format.health.unhealthy"}};e.s(["m",0,"text-[15px] leading-[22px] font-semibold","G",0,e=>p(`supports_${e}`),"a",0,e=>0===e?r.f.t("publicModelHub.format.free"):e?o.format(1e6*e):"-","k",0,e=>e?e>=1e6?`${+(e/1e6).toFixed(1)}M`:e>=1e3?`${Math.round(e/1e3)}K`:String(e):"-","M",0,()=>(0,t._h)(),"H",0,e=>{let t=e.health_status??"";return Object.hasOwn(c,t)?{tone:c[t].tone,label:r.f.t(c[t].label)}:{tone:"neutral",label:r.f.t("publicModelHub.format.notChecked")}},"S",0,e=>{let t=(0,a.i)(e);return t?Object.hasOwn(l,t)&&r.f.t(l[t])||n(t):"-"},"E",0,e=>Object.entries(e).filter(([e,t])=>e.startsWith("supports_")&&!0===t).map(([e])=>e).sort((e,t)=>u(e)-u(t)).map(p),"q",0,e=>(0,i.h)(e).logo,"P",0,e=>(0,i.h)(e).displayName.replace(/\s*\(.*\)$/,""),"W",0,(e,t=Date.now())=>{let i=e?new Date(e).getTime():0/0;if(Number.isNaN(i))return"-";let a=Math.max(0,Math.round((t-i)/6e4));if(a<1)return r.f.t("publicModelHub.format.relativeTime.justNow");if(a<60)return r.f.t("publicModelHub.format.relativeTime.minutes",{minutes:a});let l=Math.round(a/60);if(l<24)return r.f.t("publicModelHub.format.relativeTime.hours",{hours:l});let n=Math.round(l/24);return r.f.t("publicModelHub.format.relativeTime.days",{count:n})},"Q",0,e=>Object.entries(e??{}).map(([e,t])=>({title:e,url:"string"==typeof t?t:t.url,index:"string"==typeof t?0:t.index??0})).sort((e,t)=>e.index-t.index).map(({title:e,url:t})=>({title:e,url:t})),"X",0,e=>e.replaceAll("*","<model-name>")])},489432,e=>{"use strict";var t=e.i(66330),i=e.i(209261),a=e.i(909947),r=e.i(865361),l=e.i(602869),n=e.i(735450),o=e.i(913761);let s="Hello, how are you?",d=e=>{let t;if(!e.pass_through_path)return null;let i=(t=e.pass_through_methods,!t?.length||t.includes("POST")?"POST":t[0]),a=i.replace(/[\\"$`]/g,"\\$&"),r=`${(0,o.M)()}${e.pass_through_path}`.replace(/[\\"$`]/g,"\\$&");return"POST"===i?`curl -X "${a}" "${r}" \\
  -H "Authorization: Bearer your_api_key" \\
  -H "Content-Type: application/json" \\
  -d '{"input": "Hello, how are you?"}'`:`curl -X "${a}" "${r}" \\
  -H "Authorization: Bearer your_api_key"`};e.s(["c",0,e=>e.pass_through_path?d(e):e.mode&&"chat"!==e.mode?null:`curl ${(0,o.M)()}/v1/chat/completions \\
  -H "Authorization: Bearer $LITELLM_API_KEY" \\
  -H "Content-Type: application/json" \\
  -d '{
    "model": "${(0,o.X)(e.model_group)}",
    "messages": [{"role": "user", "content": "Hello"}]
  }'`,"j",0,()=>`/plugin marketplace add ${(0,o.M)()}/claude-code/marketplace.json`,"W",0,e=>{if("passthrough"===e.mode||e.pass_through_path)return d(e)??"";let i=(0,o.X)(e.model_group);if((0,n._)(e.mode))return(0,t.f)(e.mode,(0,o.M)(),i,(0,l.kR)());let u={apiKeySource:"custom",accessToken:null,apiKey:"your_api_key",inputMessage:s,chatHistory:[{role:"user",content:s,isImage:!1}],selectedTags:[],selectedVectorStores:[],selectedGuardrails:[],selectedPolicies:[],selectedMCPServers:[],endpointType:(0,r.t)(e.mode||"chat"),selectedModel:i,selectedSdk:"openai",proxySettings:{PROXY_BASE_URL:(0,o.M)()}};return(0,a.f)(u)},"g",0,d,"z",0,e=>(0,i.a)(e)])},466098,348594,831538,e=>{"use strict";var t=e.i(586448),i=e.i(602869),a=e.i(271645),r=e.i(198458),l=e.i(735450);let n="mode",o="providers",s="features",d=e=>Array.isArray(e)?e.filter(e=>"string"==typeof e):[],u=(e,t)=>{let i,a;return i=`filter[${e}][in]`,""===(a=d(t).join(","))?[]:[[i,a]]},p=e=>{switch(e.id){case n:return u(e.id,(0,l.q)(d(e.value)));case o:case s:return u(e.id,e.value);default:return[]}},c=e=>Object.fromEntries(e.flatMap(p)),m=(e,t)=>d(e.find(e=>e.id===t)?.value),g=(e,t,i)=>{let a=e.filter(e=>e.id!==t);return(Array.isArray(i)?0===i.length:""===i.trim())?a:[...a,{id:t,value:i}]};e.s(["g",0,s,"e",0,n,"T",0,o,"i",0,["model_group","mode","providers","max_input_tokens","max_output_tokens","input_cost_per_token","output_cost_per_token","rpm","tpm"],"U",0,e=>e.split("_").map(e=>e.charAt(0).toUpperCase()+e.slice(1)).join(" "),"o",0,m,"$",0,c,"R",0,g],348594);let f="/public/v1/model_hub",h=["publicModelHub","list"],_=[{id:"model_group",desc:!1}],b=async(e,t)=>{try{return await i.Mw.get(f,{query:e,signal:t})}catch(e){throw t.aborted||console.error("There was an error fetching the public model data",e),e}};e.s(["H",0,50,"Z",0,f,"t",0,e=>{let t=(0,r.f)({queryKey:h,fetchPage:b,serializeFilters:c,defaultSorting:_,defaultPageSize:50,enabled:e}),{onColumnFiltersChange:i}=t,l=(0,a.useCallback)((e,t)=>i(i=>g(i,e,t)),[i]),d=(0,a.useCallback)(e=>l(o,e),[l]),u=(0,a.useCallback)(e=>l(n,e),[l]),p=(0,a.useCallback)(e=>l(s,e),[l]);return{...t,providerValues:m(t.columnFilters,o),onProvidersChange:d,modeValues:m(t.columnFilters,n),onModesChange:u,featureValues:m(t.columnFilters,s),onFeaturesChange:p,hasActiveQuery:""!==t.searchValue.trim()||t.columnFilters.length>0}}],831538);let v=["providers","modes","features"];e.s(["f",0,e=>{let[a,r,l]=(0,t.f)({queries:v.map(t=>({queryKey:["publicModelHub","facet",t],queryFn:({signal:e})=>i.Mw.get(`${f}/${t}`,{query:{page_size:100},signal:e}),enabled:e,staleTime:1/0}))}).map(e=>e.data?.data??[]);return{providers:a,modes:r,features:l}}],466098)},799676,e=>{"use strict";var t=e.i(843476),i=e.i(271645),a=e.i(552245),r=e.i(733332);let l=i.createContext(void 0);function n(){let e=i.useContext(l);if(void 0===e)throw Error((0,r.f)(13));return e}let o={imageLoadingStatus:()=>null},s=i.forwardRef(function(e,r){let{className:n,render:s,style:d,...u}=e,[p,c]=i.useState("idle"),m=i.useMemo(()=>({imageLoadingStatus:p,setImageLoadingStatus:c}),[p,c]),g=(0,a.f)("span",e,{state:{imageLoadingStatus:p},ref:r,props:u,stateAttributesMapping:o});return(0,t.jsx)(l.Provider,{value:m,children:g})});var d=e.i(667865),u=e.i(146376),p=e.i(137584),c=e.i(209407),m=e.i(223910),g=e.i(956789);let f={...o,...c.T},h=i.forwardRef(function(e,t){let{className:r,render:l,onLoadingStatusChange:o,style:s,...c}=e,{setImageLoadingStatus:h}=n(),_=function(e,{referrerPolicy:t,crossOrigin:a,sizes:r,srcSet:l}){let[n,o]=i.useState("idle");return(0,u.f)(()=>{if(!e&&!l)return o("error"),g.x;let i=!0,n=new window.Image,s=e=>()=>{i&&o(e)};return o("loading"),n.onload=s("loaded"),n.onerror=s("error"),t&&(n.referrerPolicy=t),n.crossOrigin=a??null,r&&(n.sizes=r),l&&(n.srcset=l),e&&(n.src=e),n.complete&&o(n.naturalWidth>0?"loaded":"error"),()=>{i=!1}},[e,l,r,a,t]),n}(c.src,c),b="loaded"===_,{mounted:v,transitionStatus:y,setMounted:x}=(0,m.f)(b),w=i.useRef(null),$=(0,d.f)(e=>{o?.(e),h(e)});(0,u.f)(()=>{"idle"!==_&&$(_)},[_,$]),(0,u.f)(()=>()=>h("idle"),[h]),(0,p.f)({open:b,ref:w,onComplete(){b||x(!1)}});let k=(0,a.f)("img",e,{state:{imageLoadingStatus:_,transitionStatus:y},ref:[t,w],props:c,stateAttributesMapping:f,enabled:v});return v?k:null});var _=e.i(439957);let b=i.forwardRef(function(e,t){let{className:r,render:l,delay:s,style:d,...u}=e,{imageLoadingStatus:p}=n(),[c,m]=i.useState(void 0===s),g=(0,_.e)();return i.useEffect(()=>(void 0!==s?g.start(s,()=>m(!0)):m(!0),g.clear),[g,s]),(0,a.f)("span",e,{state:{imageLoadingStatus:p},ref:t,props:u,stateAttributesMapping:o,enabled:"loaded"!==p&&(void 0===s||c)})});e.s(["Fallback",0,b,"Image",0,h,"Root",0,s],514751);var v=e.i(514751),v=v,y=v,x=v,w=e.i(196631);let $=i.forwardRef(({className:e,...i},a)=>(0,t.jsx)(v.Root,{ref:a,"data-slot":"avatar",className:(0,w.c)("relative flex size-8 shrink-0 items-center justify-center overflow-hidden rounded-full",e),...i}));$.displayName="Avatar";let k=i.forwardRef(({className:e,...i},a)=>(0,t.jsx)(y.Image,{ref:a,"data-slot":"avatar-image",className:(0,w.c)("size-full object-cover",e),...i}));k.displayName="AvatarImage";let j=i.forwardRef(({className:e,...i},a)=>(0,t.jsx)(x.Fallback,{ref:a,"data-slot":"avatar-fallback",className:(0,w.c)("flex size-full items-center justify-center rounded-full text-xs font-medium",e),...i}));j.displayName="AvatarFallback",e.s(["E",0,$,"b",0,j,"Z",0,k],799676)},747862,e=>{"use strict";var t=e.i(843476);e.i(176782),e.i(911825);var i=e.i(225913),a=e.i(196631);e.i(772436);let r=(0,i.f)("flex w-fit items-stretch *:focus-visible:relative *:focus-visible:z-raised has-[>[data-slot=button-group]]:gap-2 has-[select[aria-hidden=true]:last-child]:[&>[data-slot=select-trigger]:last-of-type]:rounded-r-md [&>[data-slot=select-trigger]:not([class*='w-'])]:w-fit [&>input]:flex-1",{variants:{orientation:{horizontal:"*:data-slot:rounded-r-none [&>[data-slot]:not(:has(~[data-slot]))]:rounded-r-md! [&>[data-slot]~[data-slot]]:rounded-l-none [&>[data-slot]~[data-slot]]:border-l-0",vertical:"flex-col *:data-slot:rounded-b-none [&>[data-slot]:not(:has(~[data-slot]))]:rounded-b-md! [&>[data-slot]~[data-slot]]:rounded-t-none [&>[data-slot]~[data-slot]]:border-t-0"}},defaultVariants:{orientation:"horizontal"}});e.s(["f",0,function({className:e,orientation:i,...l}){return(0,t.jsx)("div",{role:"group","data-slot":"button-group","data-orientation":i,className:(0,a.c)(r({orientation:i}),e),...l})}])},808562,e=>{"use strict";var t=e.i(843476),i=e.i(271645),a=e.i(363785),r=e.i(632327),l=e.i(196631),n=e.i(170962);let o=i.createContext({size:"default",variant:"default",spacing:2,orientation:"horizontal"});e.s(["z",0,function({className:e,variant:i,size:a,spacing:n=2,orientation:s="horizontal",children:d,...u}){return(0,t.jsx)(r.f,{"data-slot":"toggle-group","data-variant":i,"data-size":a,"data-spacing":n,"data-orientation":s,style:{"--gap":n},className:(0,l.c)("group/toggle-group flex w-fit flex-row items-center gap-[--spacing(var(--gap))] rounded-md data-[spacing=0]:data-[variant=outline]:shadow-xs data-vertical:flex-col data-vertical:items-stretch",e),...u,children:(0,t.jsx)(o.Provider,{value:{variant:i,size:a,spacing:n,orientation:s},children:d})})},"H",0,function({className:e,children:r,variant:s="default",size:d="default",...u}){let p=i.useContext(o);return(0,t.jsx)(a.f,{"data-slot":"toggle-group-item","data-variant":p.variant||s,"data-size":p.size||d,"data-spacing":p.spacing,className:(0,l.c)("shrink-0 group-data-[spacing=0]/toggle-group:rounded-none group-data-[spacing=0]/toggle-group:px-2 group-data-[spacing=0]/toggle-group:shadow-none focus:z-10 focus-visible:z-10 group-data-[spacing=0]/toggle-group:has-data-[icon=inline-end]:pr-1.5 group-data-[spacing=0]/toggle-group:has-data-[icon=inline-start]:pl-1.5 group-data-horizontal/toggle-group:data-[spacing=0]:first:rounded-l-md group-data-vertical/toggle-group:data-[spacing=0]:first:rounded-t-md group-data-horizontal/toggle-group:data-[spacing=0]:last:rounded-r-md group-data-vertical/toggle-group:data-[spacing=0]:last:rounded-b-md data-[state=on]:bg-muted group-data-horizontal/toggle-group:data-[spacing=0]:data-[variant=outline]:border-l-0 group-data-vertical/toggle-group:data-[spacing=0]:data-[variant=outline]:border-t-0 group-data-horizontal/toggle-group:data-[spacing=0]:data-[variant=outline]:first:border-l group-data-vertical/toggle-group:data-[spacing=0]:data-[variant=outline]:first:border-t",(0,n.F)({variant:p.variant||s,size:p.size||d}),e),...u,children:r})}])},170962,e=>{"use strict";var t=e.i(843476),i=e.i(363785),a=e.i(225913),r=e.i(196631);let l=(0,a.f)("group/toggle inline-flex items-center justify-center gap-1 rounded-md text-sm font-medium whitespace-nowrap transition-[color,box-shadow] outline-none hover:bg-muted hover:text-foreground focus-visible:border-ring focus-visible:ring-[3px] focus-visible:ring-ring/50 disabled:pointer-events-none disabled:opacity-50 aria-invalid:border-destructive aria-invalid:ring-destructive/20 aria-pressed:bg-muted dark:aria-invalid:ring-destructive/40 [&_svg]:pointer-events-none [&_svg]:shrink-0 [&_svg:not([class*='size-'])]:size-4",{variants:{variant:{default:"bg-transparent",outline:"border border-input bg-transparent shadow-xs hover:bg-muted"},size:{default:"h-9 min-w-9 px-2.5 has-data-[icon=inline-end]:pr-2 has-data-[icon=inline-start]:pl-2",sm:"h-8 min-w-8 px-2.5 has-data-[icon=inline-end]:pr-1.5 has-data-[icon=inline-start]:pl-1.5",lg:"h-10 min-w-10 px-2.5 has-data-[icon=inline-end]:pr-2 has-data-[icon=inline-start]:pl-2"}},defaultVariants:{variant:"default",size:"default"}});e.s(["z",0,function({className:e,variant:a="default",size:n="default",...o}){return(0,t.jsx)(i.f,{"data-slot":"toggle",className:(0,r.c)(l({variant:a,size:n,className:e})),...o})},"F",0,l])},275144,e=>{"use strict";var t=e.i(843476),i=e.i(271645),a=e.i(602869),r=e.i(411382),l=e.i(54105),n=e.i(213056);let o={values:r.z.object({logo_url:l.z.string().nullish(),logo_url_dark:l.z.string().nullish(),favicon_url:l.z.string().nullish()}),logo_url_via_proxy:n.z.boolean().optional(),logo_url_dark_via_proxy:n.z.boolean().optional(),favicon_url_via_proxy:n.z.boolean().optional()},s=r.z.object(o),d=/^litellm-ui-asset:\/\/([0-9a-f]{64})$/,u=(e,t)=>{let i=d.exec(t??"")?.[1];return i?`${e}${e.includes("?")?"&":"?"}v=${i}`:e};function p(e,t){let i=s.parse(e),a=`${t??""}/get_image`,{logo_url:r,logo_url_dark:l,favicon_url:n}=i.values;return{logoUrl:i.logo_url_via_proxy?u(a,r):r||null,logoUrlDark:i.logo_url_dark_via_proxy?u(`${a}?theme=dark`,l):l||null,faviconUrl:i.favicon_url_via_proxy?u(`${t??""}/get_favicon`,n):n||null}}let c=(0,i.createContext)(void 0);e.s(["J",0,({children:e,accessToken:r})=>{let[l,n]=(0,i.useState)(null),[o,s]=(0,i.useState)(null),[d,u]=(0,i.useState)(null);return(0,i.useEffect)(()=>{(async()=>{try{let e=(0,a._h)(),t=e?`${e}/get/ui_theme_settings`:"/get/ui_theme_settings",i=await fetch(t,{method:"GET",headers:{"Content-Type":"application/json"}});if(i.ok){let t=p(await i.json(),e);n(t.logoUrl),s(t.logoUrlDark),u(t.faviconUrl)}}catch(e){console.warn("Failed to load theme settings from backend:",e)}})()},[]),(0,i.useEffect)(()=>{if(d){let e=document.querySelectorAll("link[rel*='icon']");if(e.length>0)e.forEach(e=>{e.href=d});else{let e=document.createElement("link");e.rel="icon",e.href=d,document.head.appendChild(e)}}},[d]),(0,t.jsx)(c.Provider,{value:{logoUrl:l,setLogoUrl:n,logoUrlDark:o,setLogoUrlDark:s,faviconUrl:d,setFaviconUrl:u},children:e})},"O",0,e=>d.test(e??""),"r",0,p,"i",0,()=>{let e=(0,i.useContext)(c);if(!e)throw Error("useTheme must be used within a ThemeProvider");return e}])},735450,e=>{"use strict";var t=e.i(411382),i=e.i(772325),a=e.i(54105),r=e.i(240192),l=e.i(138620);let n="https://docs.litellm.ai/docs/decisions",o=`${n}#supported-providers`,s=`${n}#self-hosted-laya-and-nimble`,d=new Set(["/v1/decisions","/v1/systemone"]),u=t.z.object({litellm_provider:a.z.string(),mode:a.z.string().nullish(),supported_endpoints:i.z.array(a.z.string()).nullish()}),p="decisions",c=["evaluation",p],m=e=>null!=e&&c.includes(e),g=e=>m(e.mode)||(e.supported_endpoints??[]).some(e=>d.has(e)),f=e=>{let t=r.z.record(a.z.string(),l.z.unknown()).safeParse(e);return t.success?Object.entries(t.data).flatMap(([e,t])=>{let i=u.safeParse(t);return i.success?[[e,i.data]]:[]}):[]},h={decisions:0,"self-hosted":1,"needs-upgrade":2},_=t.z.object({decision_model_providers:i.z.array(a.z.string())}),b=(e,t)=>e.model.length-t.model.length||e.model.localeCompare(t.model),v=(e,t,i)=>({row:e,routeOrder:h[e.route],rankInProvider:i.slice(0,t).filter(t=>t.provider===e.provider).length});e.s(["O",0,n,"d",0,p,"Z",0,o,"L",0,s,"B",0,"playground?tab=system-one","F",0,function(e){let t=f(e),i=t.filter(([,e])=>g(e)),a=new Map([...new Set(i.map(([,e])=>e.litellm_provider))].map(e=>{let i=t.filter(([,t])=>t.litellm_provider===e);return[e,{decisionOnly:i.every(([,e])=>g(e))}]}));return{models:new Set(i.map(([e])=>e)),providers:a}},"W",0,(e,t)=>f(e).filter(([,e])=>g(e)).map(([e,i])=>({model:e,provider:i.litellm_provider,route:t?.has(i.litellm_provider)?"decisions":(i.supported_endpoints??["/v1/decisions"]).includes("/v1/decisions")?null===t?"decisions":"needs-upgrade":"self-hosted"})).toSorted(b).map(v).toSorted((e,t)=>e.routeOrder-t.routeOrder||e.rankInProvider-t.rankInProvider||e.row.provider.localeCompare(t.row.provider)).map(({row:e})=>e),"i",0,e=>m(e)?p:e??void 0,"q",0,e=>e.flatMap(e=>e===p?c:[e]),"m",0,g,"_",0,m,"r",0,(e,t,i)=>void 0!==t&&e.providers.get(t)?.decisionOnly===!0||i.some(t=>e.models.has(t)),"P",0,e=>{let t=_.safeParse(e);return t.success?new Set(t.data.decision_model_providers):null}])},899426,e=>{"use strict";let t=e=>e.trim().toLowerCase();function i(e,i){let a=t(e);if(""===a)return!0;let r=i.filter(e=>"string"==typeof e).map(e=>e.toLowerCase());return!!r.some(e=>e.includes(a))||a.split(/\s+/).every(e=>r.some(t=>t.includes(e)))}e.s(["$",0,function(e,t,a){return e.filter(e=>i(t,a(e)))},"h",0,i,"e",0,function(e,i,a){let r=t(i);if(""===r)return[...e];let l=e=>{let t=a(e).toLowerCase();return 1e3*(t===r)+100*!!t.startsWith(r)+(1e3-t.length)};return[...e].sort((e,t)=>l(t)-l(e))}])}]);