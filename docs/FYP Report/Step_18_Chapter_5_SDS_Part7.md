## 5.6 User Interface Design

The User Interface (UI) of D-MRSCE is engineered using Next.js and styled comprehensively with Tailwind CSS. The core design philosophy prioritizes an immediate reduction in cognitive load for the end-user. Rather than exposing the immense mathematical complexity of vector indexing and Large Language Model (LLM) execution, the UI abstracts these operations behind a minimalist, responsive, and highly interactive Single Page Application (SPA) dashboard. Interaction rules strictly dictate that every asynchronous backend task must provide immediate, deterministic visual feedback to the user to prevent perceived system unresponsiveness.

### 5.6.1 Screen Images

To formally define the layout logic and structural positioning of the frontend application, the following mockup structural boxes (Wireframes) represent the three primary cognitive workspaces presented to the user.

#### Figure 10: Main Workspace Dashboard
The Main Dashboard serves as the central hub immediately following JSON Web Token (JWT) authentication. It aggregates fast-action ingestion points and displays recent session activity.

```text
+-----------------------------------------------------------------------------+
|  [Logo] D-MRSCE                                        [Profile] [Logout]   |
+-----------------------------------------------------------------------------+
|  +-----------------------+  +--------------------------------------------+  |
|  | Navigation Menu       |  | Welcome back, User!                        |  |
|  |                       |  |                                            |  |
|  | > Dashboard           |  |    +----------------------------------+    |  |
|  | - Document Hub        |  |    |     [ Upload New PDF ]           |    |  |
|  | - Video Manager       |  |    |    (Drag and drop .pdf here)     |    |  |
|  | - Active Chats        |  |    +----------------------------------+    |  |
|  | - Settings            |  |                                            |  |
|  |                       |  |    [ Paste YouTube URL... ] [ Import ]     |  |
|  |                       |  |                                            |  |
|  |                       |  | Recent Activity:                           |  |
|  |                       |  |  * Chat session: "AI_Research_Paper.pdf"   |  |
|  |                       |  |  * Indexed: "Stanford_Lecture_1.mp4"       |  |
|  +-----------------------+  +--------------------------------------------+  |
+-----------------------------------------------------------------------------+
```

#### Figure 11: Document Management Console
The Document Management Console provides a filtered, tabular view of the user's active knowledge base (the PostgreSQL relational tables mapping to the Qdrant vectors).

```text
+-----------------------------------------------------------------------------+
|  [Logo] D-MRSCE                                        [Profile] [Logout]   |
+-----------------------------------------------------------------------------+
|  +-----------------------+  +--------------------------------------------+  |
|  | Navigation Menu       |  | Active Knowledge Base                      |  |
|  | - Dashboard           |  |                                            |  |
|  | > Document Hub <      |  | [Filter by: All | PDF Files | YouTube]     |  |
|  | - Video Manager       |  |                                            |  |
|  | - Active Chats        |  | Title                  Type    Status      |  |
|  | - Settings            |  | ------------------------------------------ |  |
|  |                       |  | ML_Introduction.pdf    PDF     Indexed [X] |  |
|  |                       |  | CS50_Lecture_1.mp4     Video   Transcr [X] |  |
|  |                       |  | Cloud_Architecture.pdf PDF     Error   [!] |  |
|  |                       |  |                                            |  |
|  +-----------------------+  +--------------------------------------------+  |
+-----------------------------------------------------------------------------+
```

#### Figure 12: Interactive Multimodal Chat Console
The primary cognitive workspace where Retrieval-Augmented Generation occurs. The UI splits into contextual metadata on the left and dynamic conversational flow on the right.

```text
+-----------------------------------------------------------------------------+
|  [Logo] D-MRSCE                                        [Profile] [Logout]   |
+-----------------------------------------------------------------------------+
|  +-----------------------+  +--------------------------------------------+  |
|  | Active Context        |  | Chat Interface: ML_Introduction.pdf        |  |
|  |                       |  | ------------------------------------------ |  |
|  | [ML_Introduction.pdf] |  | [User]: What is a neural network?          |  |
|  |                       |  |                                            |  |
|  | Pages: 42             |  | [AI]: Based on the context, a neural       |  |
|  | Status: Indexed       |  | network is defined as a computational...   |  |
|  |                       |  |                                            |  |
|  |                       |  |   [Synthesize Audio] [View Vector Source]  |  |
|  |                       |  | ------------------------------------------ |  |
|  |                       |  | [ Type your analytical query here...   ]   |  |
|  |                       |  |                                 [ Send ]   |  |
|  +-----------------------+  +--------------------------------------------+  |
+-----------------------------------------------------------------------------+
```

<br>

### 5.6.2 Screen Objects and Actions

To exhaustively define the interaction rules mapping the visual frontend to the FastAPI backend state machines, Table 5.6.2 dictates every primary active UI element, its input triggers, and the expected deterministic system feedback loop.

**Table 5.6.2: Screen Objects and Actions Mapping**

| Object Name | Object Type | User Action / Trigger | System Response Feedback Loop |
| :--- | :--- | :--- | :--- |
| **`PDF_Dropzone`** | Drag-and-Drop Form Area | User drags and releases a `.pdf` file into the bounded UI area. | UI instantly displays a percentage progress bar. An HTTP POST request is dispatched to FastAPI. The UI polls status until it shifts from `Extracting` -> `Vectorizing` -> `Indexed`. |
| **`YouTube_URL_Input`** | Text Input Field | User pastes a string into the field. | Client-side Regex validates the string as a valid YouTube format. If valid, the field border highlights green; if invalid, it turns red with an error tooltip. |
| **`Import_Video_Btn`** | Push Button | User clicks to confirm URL import. | Button disables to prevent double-firing. UI triggers a toast notification: *"Downloading Media..."* FastAPI begins async `yt-dlp` extraction. |
| **`Data_Filter_Tabs`** | Toggle Buttons | User clicks 'PDF Files' or 'YouTube'. | The local React state (Zustand) instantly filters the visible rows in the Document Hub table without requiring a full page reload or API call. |
| **`Chat_Input_Box`** | Dynamic Text Area | User types a semantic query. | Updates local component state. The text area auto-expands vertically based on character length to maintain readability. |
| **`Send_Query_Btn`** | Push Button | User clicks button or hits `Enter`. | Submits query to backend. The chat UI immediately appends the user's message and displays a "Thinking..." skeleton loader to indicate Qdrant retrieval and LLaMA processing. |
| **`Synthesize_Audio`** | Icon Button | User clicks the speaker icon under an AI-generated summary response. | Dispatches the text payload to the MeloTTS API. The icon is dynamically replaced by an HTML5 inline `<audio>` element with play/pause controls once the `.wav` file is streamed back. |
| **`View_Source_Link`** | Hyperlink | User clicks the source icon under an AI response. | Triggers a modal popup overlay displaying the exact raw text chunk and the associated page number/timestamp retrieved from the Qdrant vector database, ensuring provenance. |
| **`Auth_Logout_Btn`** | Push Button | User clicks Logout in the header. | Clears the JWT from local storage/secure cookies. Immediately redirects the client router back to the `/login` screen. |

<div style="page-break-after: always;"></div>
